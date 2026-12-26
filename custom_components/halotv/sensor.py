"""Sensors exposing HaloTV state, including kids viewing time."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import HaloTvDataUpdateCoordinator
from .entity import HaloTvEntity


def _path(*keys: str) -> Callable[[dict[str, Any]], Any]:
    def getter(data: dict[str, Any]) -> Any:
        node: Any = data
        for key in keys:
            if not isinstance(node, dict):
                return None
            node = node.get(key)
        return node

    return getter


def _kids_remaining(data: dict[str, Any]) -> int | None:
    kids = data.get("kids") or {}
    limit = kids.get("limitMin")
    if not limit:
        return None
    return max(0, int(limit) - int(kids.get("usedMin") or 0))


def _kids_mode(data: dict[str, Any]) -> str:
    kids = data.get("kids") or {}
    if not kids.get("enabled"):
        return "off"
    return str(kids.get("kind") or "kids")


def _kids_lock(data: dict[str, Any]) -> str:
    kids = data.get("kids") or {}
    if kids.get("allowUntil") and kids["allowUntil"] > 0:
        return "allowed"
    return str(kids.get("lock") or "none")


def _allow_until(data: dict[str, Any]) -> datetime | None:
    until = (data.get("kids") or {}).get("allowUntil") or 0
    if not until or until <= 0:
        return None
    return datetime.fromtimestamp(until / 1000, tz=datetime.now().astimezone().tzinfo)


@dataclass(frozen=True, kw_only=True)
class HaloTvSensorDescription(SensorEntityDescription):
    """Sensor description with a state extractor."""

    value_fn: Callable[[dict[str, Any]], Any]


SENSORS: tuple[HaloTvSensorDescription, ...] = (
    HaloTvSensorDescription(
        key="kids_used_minutes",
        name="Kids used today",
        native_unit_of_measurement="min",
        state_class=SensorStateClass.TOTAL_INCREASING,
        icon="mdi:clock-outline",
        value_fn=_path("kids", "usedMin"),
    ),
    HaloTvSensorDescription(
        key="kids_limit_minutes",
        name="Kids daily limit",
        native_unit_of_measurement="min",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:timer-sand",
        value_fn=_path("kids", "limitMin"),
    ),
    HaloTvSensorDescription(
        key="kids_remaining_minutes",
        name="Kids remaining today",
        native_unit_of_measurement="min",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:timer-sand-complete",
        value_fn=_kids_remaining,
    ),
    HaloTvSensorDescription(
        key="kids_lock",
        name="Kids lock reason",
        icon="mdi:account-lock",
        value_fn=_kids_lock,
    ),
    HaloTvSensorDescription(
        key="kids_mode",
        name="Family mode",
        icon="mdi:account-child",
        value_fn=_kids_mode,
    ),
    HaloTvSensorDescription(
        key="kids_allow_until",
        name="Kids allowed until",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=_allow_until,
    ),
    HaloTvSensorDescription(
        key="kids_weekday_minutes",
        name="Kids weekday limit",
        native_unit_of_measurement="min",
        icon="mdi:calendar-week",
        value_fn=_path("kids", "weekdayMinutes"),
    ),
    HaloTvSensorDescription(
        key="kids_weekend_minutes",
        name="Kids weekend limit",
        native_unit_of_measurement="min",
        icon="mdi:calendar-weekend",
        value_fn=_path("kids", "weekendMinutes"),
    ),
    HaloTvSensorDescription(
        key="kids_session_minutes",
        name="Kids session length",
        native_unit_of_measurement="min",
        icon="mdi:timer-outline",
        value_fn=_path("kids", "breakEvery"),
    ),
    HaloTvSensorDescription(
        key="kids_break_minutes",
        name="Kids break length",
        native_unit_of_measurement="min",
        icon="mdi:timer-pause",
        value_fn=_path("kids", "breakMinutes"),
    ),
    HaloTvSensorDescription(
        key="kids_quiz_daily_limit",
        name="Kids daily quiz renewals",
        icon="mdi:quiz",
        value_fn=_path("kids", "quizDailyLimit"),
    ),
    HaloTvSensorDescription(
        key="kids_quiz_reward_max",
        name="Kids quiz reward",
        native_unit_of_measurement="min",
        icon="mdi:medal-outline",
        value_fn=_path("kids", "quizRewardMax"),
    ),
    HaloTvSensorDescription(
        key="wallpaper",
        name="Wallpaper",
        icon="mdi:image",
        value_fn=_path("selected"),
    ),
    HaloTvSensorDescription(
        key="screensaver",
        name="Screensaver",
        icon="mdi:television-ambient-light",
        value_fn=_path("screensaver"),
    ),
    HaloTvSensorDescription(
        key="focus_style",
        name="Focus style",
        icon="mdi:focus-field",
        value_fn=_path("focusStyle"),
    ),
    HaloTvSensorDescription(
        key="weather_place",
        name="Weather city",
        icon="mdi:map-marker",
        value_fn=_path("weather", "place"),
    ),
    HaloTvSensorDescription(
        key="weather_temperature",
        name="Weather temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement="°C",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_path("weather", "celsius"),
    ),
    HaloTvSensorDescription(
        key="weather_condition",
        name="Weather condition",
        icon="mdi:weather-partly-cloudy",
        value_fn=_path("weather", "kind"),
    ),
    HaloTvSensorDescription(
        key="hidden_apps_count",
        name="Hidden apps",
        icon="mdi:eye-off",
        value_fn=_path("layout", "hiddenCount"),
    ),
    HaloTvSensorDescription(
        key="home_columns",
        name="Home columns",
        icon="mdi:view-grid",
        value_fn=_path("layout", "columns"),
    ),
    HaloTvSensorDescription(
        key="video_room",
        name="Video wallpaper state",
        icon="mdi:movie-play",
        value_fn=_path("videoRoom"),
    ),
    HaloTvSensorDescription(
        key="edition",
        name="Edition",
        icon="mdi:tag",
        value_fn=_path("halo", "edition"),
    ),
    HaloTvSensorDescription(
        key="version",
        name="Version",
        icon="mdi:information-outline",
        value_fn=_path("halo", "version"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up HaloTV sensors."""
    coordinator: HaloTvDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        HaloTvSensor(coordinator, description) for description in SENSORS
    )


class HaloTvSensor(HaloTvEntity, SensorEntity):
    """A read-only value from the TV's state document."""

    entity_description: HaloTvSensorDescription

    def __init__(
        self,
        coordinator: HaloTvDataUpdateCoordinator,
        description: HaloTvSensorDescription,
    ) -> None:
        super().__init__(coordinator, description.key, description.name)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        """Return the value extracted from the coordinator state."""
        return self.entity_description.value_fn(self.coordinator.data or {})
