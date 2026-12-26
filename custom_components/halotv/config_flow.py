"""Config flow and options flow for HaloTV."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
import voluptuous as vol

from .api import HaloTvAuthError, HaloTvClient, HaloTvConnectionError, normalize_url
from .const import (
    CONF_PIN,
    CONF_SCAN_INTERVAL,
    CONF_URL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MIN_SCAN_INTERVAL,
)

USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_URL): str,
        vol.Optional(CONF_PIN): str,
    }
)


class HaloTvConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a HaloTV device configured from its QR-code URL."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                url = normalize_url(user_input[CONF_URL])
            except ValueError:
                errors["base"] = "invalid_url"
            else:
                client = HaloTvClient(
                    async_get_clientsession(self.hass),
                    url,
                    pin=user_input.get(CONF_PIN) or None,
                )
                await self.async_set_unique_id(client.token)
                self._abort_if_unique_id_configured()
                try:
                    await client.get_state()
                except HaloTvAuthError:
                    errors["base"] = "invalid_auth"
                except HaloTvConnectionError:
                    errors["base"] = "cannot_connect"
                except Exception:  # noqa: BLE001 - surface unexpected TV replies
                    errors["base"] = "unknown"
                else:
                    host = urlparse(url).hostname or "HaloTV"
                    return self.async_create_entry(
                        title=f"HaloTV ({host})",
                        data={CONF_URL: url, CONF_PIN: user_input.get(CONF_PIN) or ""},
                    )
        return self.async_show_form(step_id="user", data_schema=USER_SCHEMA, errors=errors)

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> FlowResult:
        """Ask for the updated URL / PIN when the TV token or PIN changes."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        reauth_entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])
        if user_input is not None and reauth_entry is not None:
            try:
                url = normalize_url(user_input[CONF_URL])
            except ValueError:
                errors["base"] = "invalid_url"
            else:
                pin = user_input.get(CONF_PIN) or ""
                client = HaloTvClient(async_get_clientsession(self.hass), url, pin=pin or None)
                try:
                    await client.get_state()
                except HaloTvAuthError:
                    errors["base"] = "invalid_auth"
                except HaloTvConnectionError:
                    errors["base"] = "cannot_connect"
                except Exception:  # noqa: BLE001
                    errors["base"] = "unknown"
                else:
                    self.hass.config_entries.async_update_entry(
                        reauth_entry,
                        data={CONF_URL: url, CONF_PIN: pin},
                        title=f"HaloTV ({urlparse(url).hostname or 'HaloTV'})",
                    )
                    await self.hass.config_entries.async_reload(reauth_entry.entry_id)
                    return self.async_abort(reason="reauth_successful")
        initial = reauth_entry.data if reauth_entry else {}
        schema = vol.Schema(
            {
                vol.Required(CONF_URL, default=initial.get(CONF_URL, "")): str,
                vol.Optional(CONF_PIN, default=initial.get(CONF_PIN, "")): str,
            }
        )
        return self.async_show_form(
            step_id="reauth_confirm", data_schema=schema, errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow handler."""
        return HaloTvOptionsFlowHandler(config_entry)


class HaloTvOptionsFlowHandler(OptionsFlow):
    """Configure polling interval and the parental PIN used by parent commands."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        self.config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                url = normalize_url(user_input[CONF_URL])
            except ValueError:
                errors["base"] = "invalid_url"
            else:
                pin = user_input.get(CONF_PIN) or ""
                if pin:
                    client = HaloTvClient(
                        async_get_clientsession(self.hass),
                        url,
                        pin=pin,
                    )
                    # /api/kids/unlock answers pinRight without changing settings.
                    try:
                        result = await client.post("api/kids/unlock", {"pin": pin})
                    except HaloTvAuthError:
                        errors["base"] = "invalid_auth"
                    except HaloTvConnectionError:
                        errors["base"] = "cannot_connect"
                    else:
                        if not result.get("pinRight"):
                            errors["base"] = "invalid_auth"
                if not errors:
                    self.hass.config_entries.async_update_entry(
                        self.config_entry,
                        data={CONF_URL: url, CONF_PIN: pin},
                    )
                    return self.async_create_entry(
                        title="",
                        data={
                            CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL]),
                        },
                    )
        data = self.config_entry.data
        options = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Required(CONF_URL, default=data.get(CONF_URL, "")): str,
                vol.Optional(CONF_PIN, default=data.get(CONF_PIN, "")): str,
                vol.Required(
                    CONF_SCAN_INTERVAL,
                    default=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                ): vol.All(vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL, max=3600)),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
