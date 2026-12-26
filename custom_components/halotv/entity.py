"""Base entity for HaloTV devices."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import HaloTvDataUpdateCoordinator


class HaloTvEntity(CoordinatorEntity[HaloTvDataUpdateCoordinator]):
    """Common device, unique ID and naming behavior for all HaloTV entities."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: HaloTvDataUpdateCoordinator,
        key: str,
        name: str,
    ) -> None:
        super().__init__(coordinator)
        platform = self.__module__.rsplit(".", 1)[-1]
        self._attr_unique_id = f"{coordinator.client.token}_{platform}_{key}"
        self._attr_name = name
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.client.token)},
            name=coordinator.config_entry.title or "HaloTV",
            manufacturer="HaloTV",
            configuration_url=coordinator.client.base_url,
        )

    @property
    def device_info(self) -> DeviceInfo:
        """Expose firmware edition and version from the TV state."""
        halo = (self.coordinator.data or {}).get("halo") or {}
        info = dict(self._attr_device_info or {})
        if halo.get("edition"):
            info["model"] = str(halo["edition"])
        if halo.get("version"):
            info["sw_version"] = str(halo["version"])
        return DeviceInfo(**info)
