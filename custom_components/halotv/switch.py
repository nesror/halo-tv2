"""Switches proxying HaloTV's boolean settings via /api/halo/settings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import HaloTvDataUpdateCoordinator
from .entity import HaloTvEntity


@dataclass(frozen=True, kw_only=True)
class HaloTvSwitchDescription(SwitchEntityDescription):
    """A setting key accepted by /api/halo/settings."""

    setting_key: str | None = None


SWITCHES: tuple[HaloTvSwitchDescription, ...] = (
    HaloTvSwitchDescription(key="show_weather", name="Show weather", setting_key="showWeather"),
    HaloTvSwitchDescription(key="simple_weather", name="Compact weather", setting_key="simpleWeather"),
    HaloTvSwitchDescription(key="screensaver_clock", name="Screensaver clock", setting_key="screensaverClock"),
    HaloTvSwitchDescription(key="wallpaper_always_moves", name="Wallpaper always moves", setting_key="wallpaperAlwaysMoves"),
    HaloTvSwitchDescription(key="show_home_time", name="Show home time", setting_key="showHomeTime"),
    HaloTvSwitchDescription(key="show_home_date", name="Show home date", setting_key="showHomeDate"),
    HaloTvSwitchDescription(key="clock_24_hour", name="24-hour clock", setting_key="clock24Hour"),
    HaloTvSwitchDescription(key="flip_clock_24_hour", name="24-hour flip clock", setting_key="flipClock24Hour"),
    HaloTvSwitchDescription(key="flip_clock_dim_text", name="Dim flip clock text", setting_key="flipClockDimText"),
    HaloTvSwitchDescription(key="flip_clock_seconds", name="Flip clock seconds", setting_key="flipClockSeconds"),
    HaloTvSwitchDescription(key="show_lunar_date", name="Show lunar date", setting_key="showLunarDate"),
    HaloTvSwitchDescription(key="show_network_speed", name="Show network speed", setting_key="showNetworkSpeed"),
    HaloTvSwitchDescription(key="show_device_capacity", name="Show device capacity", setting_key="showDeviceCapacity"),
    HaloTvSwitchDescription(key="back_starts_screensaver", name="Back starts screensaver", setting_key="backStartsScreensaver"),
    HaloTvSwitchDescription(key="video_wallpaper_muted", name="Mute video wallpaper", setting_key="videoWallpaperMuted"),
    HaloTvSwitchDescription(key="video_wallpaper_fit", name="Fit video wallpaper", setting_key="videoWallpaperFit"),
    HaloTvSwitchDescription(key="auto_clean_idle", name="Auto clean idle apps", setting_key="autoCleanIdle"),
    HaloTvSwitchDescription(key="saver_sound", name="Screensaver sound", setting_key="saverSound"),
    HaloTvSwitchDescription(key="island_enabled", name="Dynamic island", setting_key="islandEnabled"),
    HaloTvSwitchDescription(key="island_music", name="Dynamic island music", setting_key="islandMusic"),
    HaloTvSwitchDescription(key="compact_dock_corners", name="Compact dock corners", setting_key="compactDockCorners"),
    HaloTvSwitchDescription(key="magic_follow_shape", name="Magic effect follows shape", setting_key="magicFollowShape"),
    HaloTvSwitchDescription(key="builtin_weather", name="Builtin weather effect", setting_key="builtinWeather"),
    HaloTvSwitchDescription(key="show_all_names", name="Show all app names", setting_key="showAllNames"),
    HaloTvSwitchDescription(key="show_home_greeting", name="Show home greeting", setting_key="showHomeGreeting"),
    HaloTvSwitchDescription(key="show_home_avatar", name="Show home avatar", setting_key="showHomeAvatar"),
    HaloTvSwitchDescription(key="local_video_random", name="Random local videos", setting_key="localVideoRandom"),
    HaloTvSwitchDescription(key="clock_light", name="Light clock weight", setting_key="clockLight"),
    HaloTvSwitchDescription(key="one_row_home", name="Single-row home", setting_key="oneRowHome"),
    HaloTvSwitchDescription(key="peek_next_row", name="Peek next row", setting_key="peekNextRow"),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up HaloTV setting switches."""
    coordinator: HaloTvDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        HaloTvSwitch(coordinator, description) for description in SWITCHES
    )


class HaloTvSwitch(HaloTvEntity, SwitchEntity):
    """A toggle backed by /api/halo/settings."""

    entity_description: HaloTvSwitchDescription

    def __init__(
        self,
        coordinator: HaloTvDataUpdateCoordinator,
        description: HaloTvSwitchDescription,
    ) -> None:
        super().__init__(coordinator, description.key, description.name)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        """Read the value from state.halo."""
        halo = (self.coordinator.data or {}).get("halo") or {}
        value = halo.get(self.entity_description.setting_key)
        return bool(value) if value is not None else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable the setting on the TV."""
        await self.coordinator.async_call(
            "api/halo/settings",
            {"key": self.entity_description.setting_key, "value": "true"},
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable the setting on the TV."""
        await self.coordinator.async_call(
            "api/halo/settings",
            {"key": self.entity_description.setting_key, "value": "false"},
        )
