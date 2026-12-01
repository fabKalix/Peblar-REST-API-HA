"""Number: charge current limit."""

from __future__ import annotations

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.const import UnitOfElectricCurrent
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import PeblarError
from .const import CONF_MAX_CURRENT, DEFAULT_MAX_CURRENT, MIN_CHARGE_CURRENT
from .coordinator import PeblarConfigEntry, PeblarCoordinator
from .entity import PeblarWritableEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: PeblarConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([PeblarChargeCurrentNumber(entry.runtime_data)])


class PeblarChargeCurrentNumber(PeblarWritableEntity, NumberEntity):
    _attr_translation_key = "charge_current_limit_set"
    _attr_device_class = NumberDeviceClass.CURRENT
    _attr_native_unit_of_measurement = UnitOfElectricCurrent.AMPERE
    _attr_native_min_value = MIN_CHARGE_CURRENT
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER

    def __init__(self, coordinator: PeblarCoordinator) -> None:
        super().__init__(coordinator, "charge_current_limit_set")
        self._attr_native_max_value = coordinator.config_entry.options.get(
            CONF_MAX_CURRENT, DEFAULT_MAX_CURRENT
        )

    @property
    def native_value(self) -> float | None:
        ma = self.coordinator.data.ev.get("ChargeCurrentLimit")
        return None if ma is None else ma / 1000

    async def async_set_native_value(self, value: float) -> None:
        try:
            await self.coordinator.async_set_ev(ChargeCurrentLimit=int(round(value * 1000)))
        except PeblarError as err:
            raise HomeAssistantError(str(err)) from err
