"""Standard Home Assistant diagnostics support for HaloTV."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .api import HaloTvAuthError, HaloTvClient, HaloTvError
from .const import CONF_PIN, CONF_URL, DOMAIN

TO_REDACT = {"pin", "X-Aerial-Pin", "url", CONF_PIN, CONF_URL}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return redacted TV state and a diagnostic summary."""
    coordinator = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if coordinator is None:
        return {"error": "not_loaded"}
    client: HaloTvClient = coordinator.client
    result: dict[str, Any] = {
        "config_entry": async_redact_data(dict(entry.data), TO_REDACT),
        "state": async_redact_data(coordinator.data or {}, TO_REDACT),
        "token": client.token[:4] + "***",
    }
    try:
        result["summary"] = await client.request("GET", "api/diagnostics/summary")
    except (HaloTvAuthError, HaloTvError):
        result["summary"] = None
    return result
