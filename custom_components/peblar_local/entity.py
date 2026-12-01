"""Base entity."""

from __future__ import annotations

from homeassistant.const import CONF_HOST
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import PeblarCoordinator


class PeblarEntity(CoordinatorEntity[PeblarCoordinator]):
    """Common device info / unique id handling."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: PeblarCoordinator, key: str) -> None:
        super().__init__(coordinator)
        system = coordinator.data.system
        serial = system.get("ProductSn") or coordinator.config_entry.unique_id
        self._attr_unique_id = f"{serial}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, str(serial))},
            manufacturer="Peblar",
            name=f"Peblar {serial}",
            model=system.get("ProductPn"),
            serial_number=system.get("ProductSn"),
            sw_version=system.get("FirmwareVersion"),
            configuration_url=f"http://{coordinator.config_entry.data[CONF_HOST]}",
        )


class PeblarWritableEntity(PeblarEntity):
    """Entity that needs the API in ReadWrite mode."""

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.data.writable
