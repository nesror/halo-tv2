"""Image entities for the TV home preview and desktop avatar."""

from __future__ import annotations

from homeassistant.components.image import ImageEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import HaloTvDataUpdateCoordinator
from .entity import HaloTvEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up HaloTV image entities."""
    coordinator: HaloTvDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            HaloTvImage(
                coordinator,
                "home_preview",
                "Home preview",
                "api/halo/home-preview.jpg",
                "image/jpeg",
            ),
            HaloTvImage(
                coordinator,
                "avatar",
                "Desktop avatar",
                "api/halo/avatar",
                "image/png",
            ),
        ]
    )


class HaloTvImage(HaloTvEntity, ImageEntity):
    """Fetch an image directly from the TV's PhoneServer."""

    def __init__(
        self,
        coordinator: HaloTvDataUpdateCoordinator,
        key: str,
        name: str,
        path: str,
        content_type: str,
    ) -> None:
        super().__init__(coordinator, key, name)
        # HA 2026.12 ImageEntity requires access_tokens initialized by its own __init__
        ImageEntity.__init__(self, coordinator.hass)
        self._path = path
        self._attr_content_type = content_type
        self._attr_image_url = f"{coordinator.client.base_url}/{path}"

    async def async_image(self) -> bytes | None:
        """Download the current image bytes."""
        url = f"{self.coordinator.client.base_url}/{self._path}"
        try:
            response = await self.coordinator.client.session.request(
                "GET", url, timeout=self.coordinator.client.timeout
            )
        except Exception:  # noqa: BLE001 - image refresh must not break the entity
            return None
        if response.status != 200:
            return None
        return await response.read()
