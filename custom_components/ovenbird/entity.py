"""Base entity of the ovenbird integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import OvenbirdCoordinator
from .models import OvenbirdData


class OvenbirdEntity(CoordinatorEntity[OvenbirdCoordinator]):
    """An entity of the ovenbird device.

    Parameters
    ----------
    coordinator
        Coordinator of the config entry.
    description
        What the entity shows.
    """

    _attr_has_entity_name = True

    def __init__(self, coordinator: OvenbirdCoordinator, description: EntityDescription) -> None:
        """Bind the entity to the coordinator and the ovenbird device."""
        super().__init__(coordinator)
        self.entity_description = description
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        data = coordinator.data
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="ovenbird",
            manufacturer="ovenbird",
            model="Heat pump controller",
            sw_version=data.version if data is not None else None,
            configuration_url=coordinator.client.base_url,
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def data(self) -> OvenbirdData | None:
        """The latest state read from ovenbird, ``None`` before the first success."""
        return self.coordinator.data

    @property
    def available(self) -> bool:
        """Whether the last refresh succeeded and produced data."""
        return super().available and self.coordinator.data is not None
