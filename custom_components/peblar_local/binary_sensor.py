"""Binary sensors."""

from __future__ import annotations

import re

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import PeblarConfigEntry, PeblarCoordinator
from .entity import PeblarEntity

_CP_RE = re.compile(r"(?:state[ _]?)?([a-f])", re.IGNORECASE)


def cp_letter(value: object) -> str | None:
    """Extract A-F from e.g. 'State C' (None for invalid/unknown)."""
    if not isinstance(value, str):
        return None
    m = _CP_RE.fullmatch(value.strip())
    return m.group(1).upper() if m else None


async def async_setup_entry(
    hass: HomeAssistant, entry: PeblarConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    entities: list[PeblarEntity] = [
        PeblarVehicleConnected(coordinator),
        PeblarCharging(coordinator),
    ]
    if "LockState" in coordinator.data.ev:
        entities.append(PeblarSocketLock(coordinator))
    async_add_entities(entities)


class PeblarVehicleConnected(PeblarEntity, BinarySensorEntity):
    _attr_translation_key = "vehicle_connected"
    _attr_device_class = BinarySensorDeviceClass.PLUG

    def __init__(self, coordinator: PeblarCoordinator) -> None:
        super().__init__(coordinator, "vehicle_connected")

    @property
    def is_on(self) -> bool | None:
        letter = cp_letter(self.coordinator.data.ev.get("CpState"))
        return None if letter is None else letter in ("B", "C", "D")


class PeblarCharging(PeblarEntity, BinarySensorEntity):
    _attr_translation_key = "charging"
    _attr_device_class = BinarySensorDeviceClass.BATTERY_CHARGING

    def __init__(self, coordinator: PeblarCoordinator) -> None:
        super().__init__(coordinator, "charging")

    @property
    def is_on(self) -> bool | None:
        letter = cp_letter(self.coordinator.data.ev.get("CpState"))
        return None if letter is None else letter in ("C", "D")


class PeblarSocketLock(PeblarEntity, BinarySensorEntity):
    _attr_translation_key = "socket_lock"
    # For the LOCK device class, "on" means unlocked.
    _attr_device_class = BinarySensorDeviceClass.LOCK

    def __init__(self, coordinator: PeblarCoordinator) -> None:
        super().__init__(coordinator, "socket_lock")

    @property
    def is_on(self) -> bool | None:
        locked = self.coordinator.data.ev.get("LockState")
        return None if locked is None else not locked
