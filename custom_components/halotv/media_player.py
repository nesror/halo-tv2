"""Media player entity exposing HaloTV as a full-featured TV media device."""

from __future__ import annotations

import asyncio
from typing import Any
from urllib.parse import urlparse

from homeassistant.components import media_source
from homeassistant.components.media_player import (
    BrowseMedia,
    MediaPlayerDeviceClass,
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
    async_process_play_media_url,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import HaloTvDataUpdateCoordinator
from .entity import HaloTvEntity
from .tv_control import TvBridge

FEATURES = (
    MediaPlayerEntityFeature.TURN_ON
    | MediaPlayerEntityFeature.TURN_OFF
    | MediaPlayerEntityFeature.VOLUME_STEP
    | MediaPlayerEntityFeature.VOLUME_SET
    | MediaPlayerEntityFeature.VOLUME_MUTE
    | MediaPlayerEntityFeature.PLAY
    | MediaPlayerEntityFeature.PAUSE
    | MediaPlayerEntityFeature.STOP
    | MediaPlayerEntityFeature.PREVIOUS_TRACK
    | MediaPlayerEntityFeature.NEXT_TRACK
    | MediaPlayerEntityFeature.PLAY_MEDIA
    | MediaPlayerEntityFeature.BROWSE_MEDIA
    | MediaPlayerEntityFeature.SELECT_SOURCE
    | MediaPlayerEntityFeature.SELECT_SOUND_MODE
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the HaloTV media player entity."""
    coordinator: HaloTvDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    ip = urlparse(coordinator.client.base_url).hostname or ""
    bridge = TvBridge(async_get_clientsession(hass), ip)
    async_add_entities([HaloTvMediaPlayer(coordinator, bridge)], True)


class HaloTvMediaPlayer(HaloTvEntity, MediaPlayerEntity):
    """TV media player combining HaloTV state with MiTV/DLNA controls."""

    _attr_device_class = MediaPlayerDeviceClass.TV
    _attr_icon = "mdi:television"
    _attr_media_content_type = MediaType.IMAGE
    _attr_assumed_state = True

    def __init__(
        self,
        coordinator: HaloTvDataUpdateCoordinator,
        bridge: TvBridge,
    ) -> None:
        super().__init__(coordinator, "tv", "媒体播放器")
        self._tv = bridge

    @property
    def should_poll(self) -> bool:
        """Poll the MiTV/DLNA side independently of the HaloTV PhoneServer coordinator."""
        return True

    async def async_update(self) -> None:
        await self._tv.async_update()

    @property
    def supported_features(self) -> MediaPlayerEntityFeature:
        return FEATURES

    @property
    def state(self) -> MediaPlayerState:
        return MediaPlayerState(self._tv.state if self._tv.online else "off")

    @property
    def volume_level(self) -> float | None:
        return self._tv.volume_level

    @property
    def is_volume_muted(self) -> bool:
        return self._tv.is_volume_muted

    @property
    def media_duration(self) -> int | None:
        return self._tv.media_duration

    @property
    def media_position(self) -> int | None:
        return self._tv.media_position

    @property
    def media_title(self) -> str | None:
        """DLNA media title, or the active HaloTV wallpaper title."""
        if self._tv.media_title:
            return self._tv.media_title
        data = self.coordinator.data or {}
        selected = data.get("selected")
        if not selected:
            return None
        for item in data.get("wallpapers") or []:
            if isinstance(item, dict) and item.get("id") == selected:
                return str(item.get("title") or selected)
        return str(selected)

    @property
    def media_content_id(self) -> str | None:
        selected = (self.coordinator.data or {}).get("selected")
        return str(selected) if selected else None

    @property
    def app_name(self) -> str | None:
        return self._tv.app_name or ("HaloTV" if self._tv.online else None)

    @property
    def app_id(self) -> str | None:
        return self._tv.app_id

    @property
    def entity_picture(self) -> str | None:
        return self._tv.entity_picture

    @property
    def source_list(self) -> list[str] | None:
        return self._tv.source_list or None

    @property
    def source(self) -> str | None:
        if self._tv.app_name and self._tv.app_name in (self._tv.source_list or []):
            return self._tv.app_name
        return None

    @property
    def sound_mode_list(self) -> list[str]:
        return self._tv.sound_mode_list

    # ---- Commands ----

    def fire_event(self, cmd: str) -> None:
        self.hass.bus.async_fire(DOMAIN, {"entity_id": self.entity_id, "type": cmd})

    async def async_turn_off(self) -> None:
        if self._tv.online:
            await self._tv.client.keyevent("power")
            self._tv.state = "off"
            self._tv.entity_picture = None
            self.fire_event("off")

    async def async_turn_on(self) -> None:
        if not self._tv.online:
            await self._tv.client.keyevent("power")
            self._tv.online = True
        self._tv.state = "playing"
        self.fire_event("on")

    async def async_volume_up(self) -> None:
        await self._tv.client.keyevent("volumeup")
        self._tv.volume_level = min(1.0, round(self._tv.volume_level + 0.05, 2))
        self.async_write_ha_state()

    async def async_volume_down(self) -> None:
        await self._tv.client.keyevent("volumedown")
        self._tv.volume_level = max(0.0, round(self._tv.volume_level - 0.05, 2))
        self.async_write_ha_state()

    async def async_set_volume_level(self, volume: float) -> None:
        volume = max(0.0, min(1.0, volume))
        if self._tv.dlna.state != "unavailable":
            await self._tv.dlna.async_set_volume_level(volume)
            self._tv.volume_level = volume
        else:
            steps = min(10, int(round(abs(volume - self._tv.volume_level) * 20)))
            key = "volumeup" if volume > self._tv.volume_level else "volumedown"
            for _ in range(steps):
                await self._tv.client.keyevent(key)
            self._tv.volume_level = volume
        self._tv.is_volume_muted = volume == 0
        self.async_write_ha_state()

    async def async_mute_volume(self, mute: bool) -> None:
        await self.async_set_volume_level(0.0 if mute else 0.5)
        self._tv.is_volume_muted = mute
        self.async_write_ha_state()

    async def async_media_play(self) -> None:
        if not await self._tv.dlna.async_media_play():
            await self._tv.client.keyevent("enter")
            self._tv.state = "playing"

    async def async_media_pause(self) -> None:
        if not await self._tv.dlna.async_media_pause():
            await self._tv.client.keyevent("enter")
            self._tv.state = "paused"

    async def async_media_stop(self) -> None:
        if not await self._tv.dlna.async_media_stop():
            await self._tv.client.keyevent("back")

    async def async_media_next_track(self) -> None:
        await self._tv.client.keyevent("right")

    async def async_media_previous_track(self) -> None:
        await self._tv.client.keyevent("left")

    async def async_select_source(self, source: str) -> None:
        if source.lower() in self._tv.sound_mode_list:
            await self.async_select_sound_mode(source.lower())
            return
        package = self._tv.apps.get(source)
        if package:
            await self._tv.client.keyevent("home")
            await asyncio.sleep(1)
            await self._tv.client.startapp(package)
            self.fire_event(source)

    async def async_select_sound_mode(self, sound_mode: str) -> None:
        if sound_mode in self._tv.sound_mode_list:
            await self._tv.client.changesource(sound_mode)
            self.fire_event(sound_mode)

    async def async_browse_media(
        self,
        media_content_type: MediaType | str | None = None,
        media_content_id: str | None = None,
    ) -> BrowseMedia:
        return await media_source.async_browse_media(
            self.hass, media_content_id, content_filter=None
        )

    async def async_play_media(
        self,
        media_type: MediaType | str,
        media_id: str,
        **kwargs: Any,
    ) -> None:
        if media_source.is_media_source_id(media_id):
            item = await media_source.async_resolve_media(
                self.hass, media_id, self.entity_id
            )
            media_type = item.media_type
            media_id = async_process_play_media_url(self.hass, item.url)
        if media_id.startswith("http"):
            await self._tv.dlna.async_play_media(str(media_type), media_id)
            self._attr_media_content_id = media_id
            self.async_write_ha_state()

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data or {}
        halo = data.get("halo") or {}
        attrs: dict[str, Any] = {
            "platform": "halotv",
            "ip": self._tv.ip,
        }
        if data.get("screensaver"):
            attrs["screensaver"] = data["screensaver"]
        if halo.get("version"):
            attrs["version"] = halo["version"]
        if data.get("selected"):
            attrs["wallpaper"] = data["selected"]
        return attrs
