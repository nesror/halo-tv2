"""Select entities for wallpaper, screensaver and HaloTV settings."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import HaloTvDataUpdateCoordinator
from .entity import HaloTvEntity

SCREENSAVER_MODES = (
    "aerial",
    "bing_online",
    "photos",
    "flip_clock",
    "videos",
    "desktop_resume",
)

FOCUS_STYLES = (
    "standard",
    "high_contrast",
    "liquid_slide",
    "classic_glass_slide",
)

# HA option label -> value accepted by /api/halo/settings
SETTING_CHOICES: dict[str, dict[str, str]] = {
    "screensaver_minutes": {
        "never": "0",
        "2 min": "2",
        "5 min": "5",
        "10 min": "10",
        "20 min": "20",
    },
    "home_layout": {"single": "0", "peek": "1", "double_row": "2"},
    "app_name_style": {"focused": "0", "all": "1", "magic": "2"},
    "icon_shape": {"rectangle": "0", "square": "1", "circle": "2"},
    "dock_size": {"small": "0", "default": "1", "large": "2"},
    "plate_style": {"frosted": "0", "liquid": "1", "none": "2"},
    "ui_sounds": {
        "tv": "tv",
        "halo": "aerial",
        "soft": "soft",
        "pop": "pop",
        "off": "off",
    },
    "effects": {"auto": "auto", "full": "full", "lite": "lite"},
    "aerial_quality": {
        "auto": "auto",
        "1080p": "1080p",
        "4k": "4k",
        "dolby_vision": "dolby_vision",
    },
    "clock_hours": {"system": "system", "24": "24", "12": "12"},
    "clock_size_mode": {"normal": "0", "large": "1", "extra_large": "2"},
    "weather_display": {"detailed": "detailed", "simple": "simple", "off": "off"},
    "clock_position": {"status_left": "0", "center": "2", "statusbar": "3"},
    "settings_icon_visibility": {"always": "0", "fade": "1", "hidden": "2"},
    "device_capacity_position": {"under_weather": "1", "compact": "2", "off": "0"},
    "flip_clock_seconds_style": {"numeric": "0", "blinking_colon": "1"},
    "clock_text_color": {"auto": "3", "white": "0", "gray": "1", "black": "2"},
}


@dataclass(frozen=True, kw_only=True)
class HaloTvSelectDescription(SelectEntityDescription):
    """Select backed by a TV endpoint."""

    endpoint: str
    field: str
    options: tuple[str, ...] | None = None
    value_path: tuple[str, ...] = ()
    dynamic_options: bool = False


ENDPOINT_SELECTS: tuple[HaloTvSelectDescription, ...] = (
    HaloTvSelectDescription(
        key="wallpaper",
        name="Wallpaper",
        icon="mdi:image",
        endpoint="api/wallpaper",
        field="id",
        dynamic_options=True,
        value_path=("selected",),
    ),
    HaloTvSelectDescription(
        key="screensaver",
        name="Screensaver",
        icon="mdi:television-ambient-light",
        endpoint="api/screensaver",
        field="mode",
        options=SCREENSAVER_MODES,
        value_path=("screensaver",),
    ),
    HaloTvSelectDescription(
        key="focus_style",
        name="Focus style",
        icon="mdi:focus-field",
        endpoint="api/focus",
        field="style",
        options=FOCUS_STYLES,
        value_path=("focusStyle",),
    ),
)


def _path(data: dict[str, Any], *keys: str) -> Any:
    node: Any = data
    for key in keys:
        if not isinstance(node, dict):
            return None
        node = node.get(key)
    return node


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up HaloTV select entities."""
    coordinator: HaloTvDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[HaloTvEntity] = [
        HaloTvEndpointSelect(coordinator, description)
        for description in ENDPOINT_SELECTS
    ]
    for key, choices in SETTING_CHOICES.items():
        entities.append(HaloTvSettingSelect(coordinator, key, choices))
    async_add_entities(entities)


class HaloTvEndpointSelect(HaloTvEntity, SelectEntity):
    """Select backed by a dedicated PhoneServer endpoint."""

    entity_description: HaloTvSelectDescription

    def __init__(
        self,
        coordinator: HaloTvDataUpdateCoordinator,
        description: HaloTvSelectDescription,
    ) -> None:
        super().__init__(coordinator, description.key, description.name)
        self.entity_description = description

    @property
    def options(self) -> list[str]:
        """Return available wallpaper IDs or the static option list."""
        description = self.entity_description
        if description.dynamic_options:
            items = (self.coordinator.data or {}).get("wallpapers") or []
            ids = [str(item["id"]) for item in items if isinstance(item, dict) and "id" in item]
            current = _path(self.coordinator.data or {}, *description.value_path)
            if current and str(current) not in ids:
                ids.insert(0, str(current))
            return ids
        return list(description.options or ())

    @property
    def current_option(self) -> str | None:
        """Return the currently selected option."""
        value = _path(self.coordinator.data or {}, *self.entity_description.value_path)
        return str(value) if value is not None else None

    async def async_select_option(self, option: str) -> None:
        """Send the selected option to the TV."""
        await self.coordinator.async_call(
            self.entity_description.endpoint,
            {self.entity_description.field: option},
        )


class HaloTvSettingSelect(HaloTvEntity, SelectEntity):
    """Select backed by /api/halo/settings."""

    def __init__(
        self,
        coordinator: HaloTvDataUpdateCoordinator,
        setting_key: str,
        choices: Mapping[str, str],
    ) -> None:
        super().__init__(coordinator, f"setting_{setting_key}", setting_key)
        self._setting_key = setting_key
        self._choices = dict(choices)
        self._reverse = {value: label for label, value in choices.items()}
        self._attr_options = list(choices.keys())

    @property
    def current_option(self) -> str | None:
        """Translate the TV's raw setting value into the HA option label."""
        halo = (self.coordinator.data or {}).get("halo") or {}
        raw = halo.get(self._setting_key)
        if raw is None:
            return None
        return self._reverse.get(str(raw), str(raw))

    async def async_select_option(self, option: str) -> None:
        """Write the translated value to the TV."""
        if option not in self._choices:
            raise ValueError(f"Unknown option {option}")
        await self.coordinator.async_call(
            "api/halo/settings",
            {"key": self._setting_key, "value": self._choices[option]},
        )
