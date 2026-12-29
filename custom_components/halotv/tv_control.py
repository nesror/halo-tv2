"""Xiaomi TV control bridge used by the HaloTV media player.

The MiTV3S exposes a local controller on port 6095 (the same API used by the
installed ``xiaomi_tv`` integration) and optionally a DLNA renderer on 49152.
Everything here is async so polling never blocks Home Assistant's event loop.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
import hashlib
import hmac
import logging
import time
from typing import Any
from urllib.parse import urlencode

import aiohttp

_LOGGER = logging.getLogger(__name__)

_OPAQUE_TOKEN = "881fd5a8c94b4945b46527b07eca2431"
_OPAQUE_KEY = "2840d5f0d078472dbc5fb78e39da123e"
_SOUND_MODES = (
    "hdmi1", "hdmi2", "hdmi3", "gallery", "aux",
    "tv", "vga", "av", "dtmb", "adb",
)


async def async_check_port(ip: str, port: int, timeout: float = 1.0) -> bool:
    """Non-blocking TCP reachability check."""
    try:
        _, writer = await asyncio.wait_for(
            asyncio.open_connection(ip, port), timeout=timeout
        )
        writer.close()
        return True
    except (OSError, asyncio.TimeoutError):
        return False


def with_opaque(params: dict[str, Any], token: str | None = None) -> dict[str, Any]:
    """Sign MiTV controller parameters with the opaque HMAC."""
    signed = dict(params)
    signed.update({"timestamp": int(time.time() * 1000), "token": token or _OPAQUE_TOKEN})
    signed["opaque"] = hmac.new(
        _OPAQUE_KEY.encode(), urlencode(signed).encode(), hashlib.sha1
    ).hexdigest()
    signed.pop("token", None)
    return signed


class MitvClient:
    """Async client for the MiTV port 6095 controller API."""

    def __init__(self, session: aiohttp.ClientSession, ip: str) -> None:
        self.session = session
        self.ip = ip

    async def request(self, action: str, **params: Any) -> dict[str, Any] | None:
        """Call one controller action; return its ``data`` object or None."""
        query = urlencode({"action": action, **params})
        url = f"http://{self.ip}:6095/controller?{query}"
        try:
            async with self.session.get(url, timeout=aiohttp.ClientTimeout(total=2)) as resp:
                body = await resp.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, OSError):
            return None
        if not isinstance(body, dict) or body.get("status") != 0 or body.get("msg") != "success":
            return None
        data = body.get("data")
        return data if isinstance(data, dict) else {}

    async def keyevent(self, key: str) -> bool:
        return await self.request("keyevent", keycode=key) is not None

    async def startapp(self, package: str) -> bool:
        return await self.request("startapp", type="packagename", packagename=package) is not None

    async def changesource(self, source: str) -> bool:
        return await self.request("changesource", source=source) is not None

    async def getinstalledapp(self) -> list[dict[str, Any]]:
        data = await self.request("getinstalledapp", count=999, changeIcon=1)
        apps = (data or {}).get("AppInfo")
        return apps if isinstance(apps, list) else []

    async def getsysteminfo(self) -> dict[str, Any]:
        return (await self.request("getsysteminfo")) or {}

    async def capturescreen(self) -> dict[str, str] | None:
        """Capture the current screen and return the signed resource URL plus foreground app."""
        signed = with_opaque({"action": "capturescreen", "compressrate": 100})
        signed.pop("action", None)
        data = await self.request("capturescreen", **signed)
        if not data or data.get("code") != 0:
            return None
        token = data.get("token")
        params = with_opaque({"action": "getResource", "name": "screenCapture"}, token)
        return {
            "url": f"http://{self.ip}:6095/request?{urlencode(params)}",
            "id": str(data.get("pkg") or ""),
            "name": str(data.get("label") or ""),
        }


class MediaDLNA:
    """Optional UPnP/DLNA renderer support (mirrors xiaomi_tv/dlna.py)."""

    def __init__(self, ip: str) -> None:
        self.ip = ip
        self.dlna: Any = None

    @property
    def state(self) -> str:
        if self.dlna is not None:
            from async_upnp_client.profiles.dlna import TransportState

            if self.dlna.transport_state in (TransportState.PLAYING, TransportState.TRANSITIONING):
                return "playing"
            if self.dlna.transport_state in (
                TransportState.PAUSED_PLAYBACK, TransportState.PAUSED_RECORDING
            ):
                return "paused"
        return "unavailable"

    @property
    def media_duration(self) -> int | None:
        return getattr(self.dlna, "media_duration", None) if self.dlna else None

    @property
    def media_position(self) -> int | None:
        return getattr(self.dlna, "media_position", None) if self.dlna else None

    @property
    def media_title(self) -> str | None:
        return getattr(self.dlna, "media_title", None) if self.dlna else None

    async def async_update(self) -> None:
        if not await async_check_port(self.ip, 49152):
            self.dlna = None
            return
        try:
            from async_upnp_client.aiohttp import AiohttpRequester
            from async_upnp_client.client_factory import UpnpFactory
            from async_upnp_client.profiles.dlna import DmrDevice

            requester = AiohttpRequester()
            factory = UpnpFactory(requester)
            device = await factory.async_create_device(
                f"http://{self.ip}:49152/description.xml"
            )
            self.dlna = DmrDevice(device, lambda **_: None)
        except Exception as err:  # noqa: BLE001 - optional capability
            _LOGGER.debug("HaloTV DLNA unavailable: %s", err)
            self.dlna = None

    async def async_media_play(self) -> bool:
        if self.state == "paused" and self.dlna is not None:
            await self.dlna.async_play()
            return True
        return False

    async def async_media_pause(self) -> bool:
        if self.state == "playing" and self.dlna is not None:
            await self.dlna.async_pause()
            return True
        return False

    async def async_media_stop(self) -> bool:
        if self.dlna is not None and self.state in ("playing", "paused"):
            await self.dlna.async_stop()
            return True
        return False

    async def async_set_volume_level(self, volume: float) -> None:
        if self.dlna is not None and self.state != "unavailable":
            await self.dlna.async_set_volume_level(volume)

    async def async_play_media(self, media_type: str, media_id: str) -> None:
        if self.dlna is None:
            return
        from .dlna_helpers import MEDIA_UPNP_CLASS_MAP, play_media

        await play_media(self.dlna, media_type, media_id)


class TvBridge:
    """Combine MiTV controller, DLNA and screenshot state for one TV."""

    def __init__(self, session: aiohttp.ClientSession, ip: str) -> None:
        self.ip = ip
        self.client = MitvClient(session, ip)
        self.dlna = MediaDLNA(ip)
        self.online: bool = False
        self.fail_count: int = 0
        self.state: str = "off"
        self.volume_level: float = 1.0
        self.is_volume_muted: bool = False
        self.app_id: str | None = None
        self.app_name: str | None = None
        self.device_name: str | None = None
        self.entity_picture: str | None = None
        self.source_list: list[str] = []
        self.apps: dict[str, str] = {}
        self.sound_mode_list: list[str] = list(_SOUND_MODES)
        self.media_duration: int | None = None
        self.media_position: int | None = None
        self.media_title: str | None = None
        self._update_at: datetime | None = None
        self._lock = asyncio.Lock()

    async def async_update(self) -> None:
        """Poll the TV, refreshing slow-changing data at most every 20 seconds."""
        async with self._lock:
            self.online = await async_check_port(self.ip, 6095)
            if not self.online:
                self.fail_count = min(self.fail_count + 1, 2)
                if self.fail_count >= 2:
                    self.state = "off"
                    self.entity_picture = None
                    self.app_id = None
                    self.app_name = None
                    self.device_name = None
                    self.dlna.dlna = None
                return

            self.fail_count = 0
            dlna_state = self.dlna.state
            self.state = "paused" if dlna_state == "paused" else "playing"
            now = datetime.now()
            if self._update_at and now - self._update_at < timedelta(seconds=20):
                return
            self._update_at = now

            self.media_duration = self.dlna.media_duration
            self.media_position = self.dlna.media_position
            self.media_title = self.dlna.media_title

            if not self.apps:
                app_info = await self.client.getinstalledapp()
                for item in app_info:
                    name = item.get("AppName")
                    package = item.get("PackageName")
                    if name and package:
                        self.apps[name] = package
                self.source_list = list(self.apps) + [m.upper() for m in self.sound_mode_list]

            info = await self.client.getsysteminfo()
            if info.get("devicename"):
                self.device_name = str(info["devicename"])

            shot = await self.client.capturescreen()
            if shot:
                self.entity_picture = shot["url"]
                self.app_id = shot["id"] or None
                self.app_name = shot["name"] or None

            await self.dlna.async_update()
