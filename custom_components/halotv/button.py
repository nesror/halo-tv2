"""Buttons for kids mode actions and TV maintenance commands."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_PIN, DOMAIN
from .coordinator import HaloTvDataUpdateCoordinator
from .entity import HaloTvEntity


@dataclass(frozen=True, kw_only=True)
class HaloTvButtonDescription(ButtonEntityDescription):
    """A command button on the TV."""

    action: Callable[[HaloTvDataUpdateCoordinator, str], Awaitable[None]]


async def _post(
    coordinator: HaloTvDataUpdateCoordinator,
    path: str,
    data: dict[str, str] | None = None,
) -> None:
    await coordinator.async_call(path, data)


async def _kids_allow(
    coordinator: HaloTvDataUpdateCoordinator,
    _pin: str,
    minutes: int,
) -> None:
    await coordinator.async_call("api/kids/allow", {"minutes": str(minutes)})


async def _kids_unlock(
    coordinator: HaloTvDataUpdateCoordinator,
    pin: str,
) -> None:
    await coordinator.async_call("api/kids/unlock", {"pin": pin})


async def _refresh(
    coordinator: HaloTvDataUpdateCoordinator,
    _pin: str,
) -> None:
    await coordinator.async_request_refresh()


BUTTONS: tuple[HaloTvButtonDescription, ...] = (
    HaloTvButtonDescription(
        key="kids_start",
        name="Resume family mode",
        icon="mdi:play",
        action=lambda c, p: _post(c, "api/kids/start"),
    ),
    HaloTvButtonDescription(
        key="kids_leave",
        name="Exit family mode",
        icon="mdi:exit-run",
        action=lambda c, p: _post(c, "api/kids/leave"),
    ),
    HaloTvButtonDescription(
        key="kids_unlock",
        name="Unlock parental PIN",
        icon="mdi:key",
        action=_kids_unlock,
    ),
    HaloTvButtonDescription(
        key="kids_allow_15",
        name="Allow 15 more minutes",
        icon="mdi:clock-plus",
        action=lambda c, p: _kids_allow(c, p, 15),
    ),
    HaloTvButtonDescription(
        key="kids_allow_30",
        name="Allow 30 more minutes",
        icon="mdi:clock-plus",
        action=lambda c, p: _kids_allow(c, p, 30),
    ),
    HaloTvButtonDescription(
        key="kids_allow_60",
        name="Allow 60 more minutes",
        icon="mdi:clock-plus",
        action=lambda c, p: _kids_allow(c, p, 60),
    ),
    HaloTvButtonDescription(
        key="kids_allow_rest_of_day",
        name="Allow for rest of day",
        icon="mdi:clock-check",
        action=lambda c, p: _kids_allow(c, p, 0),
    ),
    HaloTvButtonDescription(
        key="weather_auto",
        name="Use TV network location",
        icon="mdi:crosshairs-gps",
        action=lambda c, p: _post(c, "api/weather/auto"),
    ),
    HaloTvButtonDescription(
        key="avatar_remove",
        name="Remove home avatar",
        icon="mdi:account-remove",
        action=lambda c, p: _post(c, "api/halo/avatar/remove"),
    ),
    HaloTvButtonDescription(
        key="refresh",
        name="Refresh TV state",
        icon="mdi:refresh",
        action=_refresh,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up HaloTV command buttons."""
    coordinator: HaloTvDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        HaloTvButton(coordinator, description) for description in BUTTONS
    )


class HaloTvButton(HaloTvEntity, ButtonEntity):
    """A command button invoking one PhoneServer endpoint."""

    entity_description: HaloTvButtonDescription

    def __init__(
        self,
        coordinator: HaloTvDataUpdateCoordinator,
        description: HaloTvButtonDescription,
    ) -> None:
        super().__init__(coordinator, description.key, description.name)
        self.entity_description = description

    async def async_press(self) -> None:
        """Run the button's action."""
        pin = self.coordinator.config_entry.data.get(CONF_PIN) or ""
        await self.entity_description.action(self.coordinator, pin)
