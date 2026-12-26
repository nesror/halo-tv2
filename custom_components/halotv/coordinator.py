"""Coordinator for HaloTV state polling and command dispatch."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import HaloTvAuthError, HaloTvClient, HaloTvError
from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class HaloTvDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Keep entities in sync with the TV's ``/api/state`` document."""

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        client: HaloTvClient,
        config_entry: ConfigEntry,
    ) -> None:
        interval = config_entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN} ({client.token[:8]})",
            update_interval=timedelta(seconds=max(5, int(interval))),
        )
        self.client = client
        self.config_entry = config_entry

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self.client.get_state()
        except HaloTvAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except HaloTvError as err:
            raise UpdateFailed(str(err)) from err

    async def async_call(
        self,
        path: str,
        data: Mapping[str, Any] | None = None,
        *,
        pin: str | None = None,
        params: Mapping[str, Any] | None = None,
        raw: bytes | None = None,
        content_type: str | None = None,
        extra_headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Execute a TV command and immediately push the returned state to entities."""
        try:
            result = await self.client.post(
                path,
                data,
                pin=pin,
                params=params,
                raw=raw,
                content_type=content_type,
                extra_headers=extra_headers,
                timeout=timeout,
            )
        except HaloTvAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except HaloTvError as err:
            raise HomeAssistantError(str(err)) from err

        # Almost every PhoneServer POST returns the complete state document.
        if "halo" in result or "kids" in result:
            self.async_set_updated_data(result)

        if result.get("kidsLocked"):
            raise HomeAssistantError("HaloTV requires the parental PIN; configure it in the integration options.")
        if result.get("desktopLocked"):
            raise HomeAssistantError("HaloTV desktop appearance is locked; unlock it on the TV first.")
        return result
