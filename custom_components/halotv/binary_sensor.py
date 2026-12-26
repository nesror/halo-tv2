"""Binary sensors exposing HaloTV modes and lock flags."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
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


@dataclass(frozen=True, kw_only=True)
class HaloTvBinarySensorDescription(BinarySensorEntityDescription):
    """Binary sensor description with a state extractor."""

    value_fn: Callable[[dict[str, Any]], bool | None]


BINARY_SENSORS: tuple[HaloTvBinarySensorDescription, ...] = (
    HaloTvBinarySensorDescription(
        key="kids_enabled",
        name="Family mode enabled",
        device_class=BinarySensorDeviceClass.RUNNING,
        value_fn=_path("kids", "enabled"),
    ),
    HaloTvBinarySensorDescription(
        key="kids_active",
        name="Family mode active",
        device_class=BinarySensorDeviceClass.RUNNING,
        value_fn=_path("kids", "active"),
    ),
    HaloTvBinarySensorDescription(
        key="kids_locked",
        name="Kids viewing locked",
        device_class=BinarySensorDeviceClass.LOCK,
        value_fn=lambda data: bool((data.get("kids") or {}).get("lock"))
        and not (data.get("kids") or {}).get("allowUntil"),
    ),
    HaloTvBinarySensorDescription(
        key="kids_pin_set",
        name="Parental PIN set",
        device_class=BinarySensorDeviceClass.LOCK,
        value_fn=_path("kids", "pinSet"),
    ),
    HaloTvBinarySensorDescription(
        key="kids_guard",
        name="Home Guard running",
        device_class=BinarySensorDeviceClass.RUNNING,
        value_fn=_path("kids", "guard"),
    ),
    HaloTvBinarySensorDescription(
        key="kids_block_others",
        name="Kids block other apps",
        value_fn=_path("kids", "blockOthers"),
    ),
    HaloTvBinarySensorDescription(
        key="desktop_lock",
        name="Desktop appearance locked",
        device_class=BinarySensorDeviceClass.LOCK,
        value_fn=_path("halo", "desktopLocked"),
    ),
    HaloTvBinarySensorDescription(
        key="layout_ready",
        name="Home layout ready",
        value_fn=_path("layout", "ready"),
    ),
    HaloTvBinarySensorDescription(
        key="show_weather",
        name="Weather shown",
        value_fn=_path("showWeather"),
    ),
    HaloTvBinarySensorDescription(
        key="weather_auto",
        name="Weather auto location",
        value_fn=_path("weather", "chosen"),
    ),
    HaloTvBinarySensorDescription(
        key="wallpaper_always_moves",
        name="Wallpaper always moves",
        value_fn=_path("wallpaperAlwaysMoves"),
    ),
    HaloTvBinarySensorDescription(
        key="screensaver_clock",
        name="Screensaver clock",
        value_fn=_path("screensaverClock"),
    ),
    HaloTvBinarySensorDescription(
        key="video_enabled",
        name="Video wallpaper enabled",
        value_fn=_path("videoEnabled"),
    ),
    HaloTvBinarySensorDescription(
        key="online_video_enabled",
        name="Online video enabled",
        value_fn=_path("halo", "onlineVideoEnabled"),
    ),
    HaloTvBinarySensorDescription(
        key="island_enabled",
        name="Dynamic island enabled",
        value_fn=_path("halo", "islandEnabled"),
    ),
    HaloTvBinarySensorDescription(
        key="island_music",
        name="Dynamic island music",
        value_fn=_path("halo", "islandMusic"),
    ),
    HaloTvBinarySensorDescription(
        key="auto_clean_idle",
        name="Auto clean idle apps",
        value_fn=_path("halo", "autoCleanIdle"),
    ),
    HaloTvBinarySensorDescription(
        key="back_starts_screensaver",
        name="Back starts screensaver",
        value_fn=_path("halo", "backStartsScreensaver"),
    ),
    HaloTvBinarySensorDescription(
        key="show_home_time",
        name="Show home time",
        value_fn=_path("halo", "showHomeTime"),
    ),
    HaloTvBinarySensorDescription(
        key="show_home_date",
        name="Show home date",
        value_fn=_path("halo", "showHomeDate"),
    ),
    HaloTvBinarySensorDescription(
        key="show_lunar_date",
        name="Show lunar date",
        value_fn=_path("halo", "showLunarDate"),
    ),
    HaloTvBinarySensorDescription(
        key="show_network_speed",
        name="Show network speed",
        value_fn=_path("halo", "showNetworkSpeed"),
    ),
    HaloTvBinarySensorDescription(
        key="show_device_capacity",
        name="Show device capacity",
        value_fn=_path("halo", "showDeviceCapacity"),
    ),
    HaloTvBinarySensorDescription(
        key="flip_clock_seconds",
        name="Flip clock seconds",
        value_fn=_path("halo", "flipClockSeconds"),
    ),
    HaloTvBinarySensorDescription(
        key="saver_sound",
        name="Screensaver sound",
        value_fn=_path("halo", "saverSound"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up HaloTV binary sensors."""
    coordinator: HaloTvDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        HaloTvBinarySensor(coordinator, description) for description in BINARY_SENSORS
    )


class HaloTvBinarySensor(HaloTvEntity, BinarySensorEntity):
    """A boolean value from the TV's state document."""

    entity_description: HaloTvBinarySensorDescription

    def __init__(
        self,
        coordinator: HaloTvDataUpdateCoordinator,
        description: HaloTvBinarySensorDescription,
    ) -> None:
        super().__init__(coordinator, description.key, description.name)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        """Return the boolean state."""
        value = self.entity_description.value_fn(self.coordinator.data or {})
        return bool(value) if value is not None else None
