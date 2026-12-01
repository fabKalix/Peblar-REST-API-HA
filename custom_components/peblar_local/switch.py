"""Switches: charging enable and single-phase mode."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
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
    coordinator = entry.runtime_data
    entities: list[PeblarWritableEntity] = [PeblarChargingSwitch(coordinator)]
    if coordinator.data.system.get("Force1PhaseAllowed"):
        entities.append(PeblarForce1PhaseSwitch(coordinator))
    async_add_entities(entities)


class PeblarChargingSwitch(PeblarWritableEntity, SwitchEntity):
    """On = current limit >= 6 A; off = limit 0 (pause).

    Note: the charger allows pausing at most 3 times per 10 minutes.
    """

    _attr_translation_key = "charging_enabled"

    def __init__(self, coordinator: PeblarCoordinator) -> None:
        super().__init__(coordinator, "charging_enabled")

    @property
    def is_on(self) -> bool | None:
        limit = self.coordinator.data.ev.get("ChargeCurrentLimit")
        return None if limit is None else limit >= MIN_CHARGE_CURRENT * 1000

    async def async_turn_on(self, **kwargs: Any) -> None:
        max_ma = self.coordinator.config_entry.options.get(
            CONF_MAX_CURRENT, DEFAULT_MAX_CURRENT
        ) * 1000
        await self._set(ChargeCurrentLimit=self.coordinator.last_charge_limit_ma or max_ma)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._set(ChargeCurrentLimit=0)

    async def _set(self, **fields: Any) -> None:
        try:
            await self.coordinator.async_set_ev(**fields)
        except PeblarError as err:
            raise HomeAssistantError(str(err)) from err


class PeblarForce1PhaseSwitch(PeblarWritableEntity, SwitchEntity):
    _attr_translation_key = "force_single_phase"

    def __init__(self, coordinator: PeblarCoordinator) -> None:
        super().__init__(coordinator, "force_single_phase")

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.ev.get("Force1Phase")

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._set(False)

    async def _set(self, value: bool) -> None:
        try:
            await self.coordinator.async_set_ev(Force1Phase=value)
        except PeblarError as err:
            raise HomeAssistantError(str(err)) from err
