"""Number entities for HaloTV numeric settings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.number import NumberEntity, NumberEntityDescription, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import HaloTvDataUpdateCoordinator
from .entity import HaloTvEntity


@dataclass(frozen=True, kw_only=True)
class HaloTvNumberDescription(NumberEntityDescription):
    """Numeric setting key accepted by /api/halo/settings."""

    setting_key: str | None = None


NUMBERS: tuple[HaloTvNumberDescription, ...] = (
    HaloTvNumberDescription(
        key="bing_minutes",
        name="Bing rotation interval",
        setting_key="bingMinutes",
        native_min_value=-1,
        native_max_value=10080,
        native_step=1,
        mode=NumberMode.BOX,
        icon="mdi:rotate-right",
    ),
    HaloTvNumberDescription(
        key="video_minutes",
        name="Online video rotation interval",
        setting_key="videoMinutes",
        native_min_value=-1,
        native_max_value=10080,
        native_step=1,
        mode=NumberMode.BOX,
        icon="mdi:video",
    ),
    HaloTvNumberDescription(
        key="local_photo_minutes",
        name="Local photo rotation interval",
        setting_key="localPhotoMinutes",
        native_min_value=-1,
        native_max_value=10080,
        native_step=1,
        mode=NumberMode.BOX,
        icon="mdi:image-multiple",
    ),
    HaloTvNumberDescription(
        key="local_video_minutes",
        name="Local video rotation interval",
        setting_key="localVideoMinutes",
        native_min_value=-1,
        native_max_value=10080,
        native_step=1,
        mode=NumberMode.BOX,
        icon="mdi:film",
    ),
    HaloTvNumberDescription(
        key="home_columns",
        name="Home columns",
        setting_key="homeColumns",
        native_min_value=4,
        native_max_value=8,
        native_step=1,
        icon="mdi:view-grid",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up HaloTV number entities."""
    coordinator: HaloTvDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        HaloTvNumber(coordinator, description) for description in NUMBERS
    )


class HaloTvNumber(HaloTvEntity, NumberEntity):
    """A numeric value backed by /api/halo/settings."""

    entity_description: HaloTvNumberDescription

    def __init__(
        self,
        coordinator: HaloTvDataUpdateCoordinator,
        description: HaloTvNumberDescription,
    ) -> None:
        super().__init__(coordinator, description.key, description.name)
        self.entity_description = description

    @property
    def native_value(self) -> float | None:
        """Return the current numeric setting."""
        halo = (self.coordinator.data or {}).get("halo") or {}
        value = halo.get(self.entity_description.setting_key)
        try:
            return float(value) if value is not None else None
        except (TypeError, ValueError):
            return None

    async def async_set_native_value(self, value: float) -> None:
        """Write the new numeric value to the TV."""
        await self.coordinator.async_call(
            "api/halo/settings",
            {"key": self.entity_description.setting_key, "value": str(int(value))},
        )
