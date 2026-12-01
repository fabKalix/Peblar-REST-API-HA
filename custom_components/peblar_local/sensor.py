"""Sensors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTime,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import PeblarConfigEntry, PeblarCoordinator, PeblarData
from .entity import PeblarEntity


def _scaled(source: str, key: str, divisor: float = 1) -> Callable[[PeblarData], Any]:
    def fn(data: PeblarData) -> Any:
        value = getattr(data, source).get(key)
        if value is None:
            return None
        return value / divisor if divisor != 1 else value

    return fn


def _raw(source: str, key: str) -> Callable[[PeblarData], Any]:
    return lambda data: getattr(data, source).get(key)


def _has(source: str, key: str) -> Callable[[PeblarData], bool]:
    return lambda data: getattr(data, source).get(key) is not None


def _phases(n: int) -> Callable[[PeblarData], bool]:
    return lambda data: (data.system.get("PhaseCount") or 1) >= n


@dataclass(frozen=True, kw_only=True)
class PeblarSensorDescription(SensorEntityDescription):
    value_fn: Callable[[PeblarData], Any]
    exists_fn: Callable[[PeblarData], bool] = lambda _: True


def _phase_sensors() -> list[PeblarSensorDescription]:
    out: list[PeblarSensorDescription] = []
    for n in (1, 2, 3):
        exists = _phases(n)
        out += [
            PeblarSensorDescription(
                key=f"current_phase_{n}",
                translation_key=f"current_phase_{n}",
                device_class=SensorDeviceClass.CURRENT,
                native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
                state_class=SensorStateClass.MEASUREMENT,
                suggested_display_precision=2,
                value_fn=_scaled("meter", f"CurrentPhase{n}", 1000),
                exists_fn=exists,
            ),
            PeblarSensorDescription(
                key=f"voltage_phase_{n}",
                translation_key=f"voltage_phase_{n}",
                device_class=SensorDeviceClass.VOLTAGE,
                native_unit_of_measurement=UnitOfElectricPotential.VOLT,
                state_class=SensorStateClass.MEASUREMENT,
                suggested_display_precision=0,
                value_fn=_raw("meter", f"VoltagePhase{n}"),
                exists_fn=exists,
            ),
            PeblarSensorDescription(
                key=f"power_phase_{n}",
                translation_key=f"power_phase_{n}",
                device_class=SensorDeviceClass.POWER,
                native_unit_of_measurement=UnitOfPower.WATT,
                state_class=SensorStateClass.MEASUREMENT,
                value_fn=_raw("meter", f"PowerPhase{n}"),
                exists_fn=exists,
            ),
        ]
    return out


SENSORS: tuple[PeblarSensorDescription, ...] = (
    *_phase_sensors(),
    PeblarSensorDescription(
        key="power_total",
        translation_key="power_total",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_raw("meter", "PowerTotal"),
    ),
    PeblarSensorDescription(
        key="energy_total",
        translation_key="energy_total",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=2,
        value_fn=_scaled("meter", "EnergyTotal", 1000),
    ),
    PeblarSensorDescription(
        key="energy_session",
        translation_key="energy_session",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=2,
        value_fn=_scaled("meter", "EnergySession", 1000),
    ),
    PeblarSensorDescription(
        key="cp_state",
        translation_key="cp_state",
        value_fn=_raw("ev", "CpState"),
    ),
    PeblarSensorDescription(
        key="charge_current_limit",
        translation_key="charge_current_limit",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_scaled("ev", "ChargeCurrentLimit", 1000),
    ),
    PeblarSensorDescription(
        key="charge_current_limit_actual",
        translation_key="charge_current_limit_actual",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_scaled("ev", "ChargeCurrentLimitActual", 1000),
    ),
    PeblarSensorDescription(
        key="charge_current_limit_source",
        translation_key="charge_current_limit_source",
        value_fn=_raw("ev", "ChargeCurrentLimitSource"),
    ),
    PeblarSensorDescription(
        key="wlan_signal",
        translation_key="wlan_signal",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_raw("system", "WlanSignalStrength"),
        exists_fn=_has("system", "WlanSignalStrength"),
    ),
    PeblarSensorDescription(
        key="cellular_signal",
        translation_key="cellular_signal",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_raw("system", "CellularSignalStrength"),
        exists_fn=_has("system", "CellularSignalStrength"),
    ),
    PeblarSensorDescription(
        key="uptime",
        translation_key="uptime",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        suggested_unit_of_measurement=UnitOfTime.HOURS,
        suggested_display_precision=1,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=_raw("system", "Uptime"),
    ),
    PeblarSensorDescription(
        key="active_errors",
        translation_key="active_errors",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: len(d.system.get("ActiveErrorCodes") or []),
    ),
    PeblarSensorDescription(
        key="active_warnings",
        translation_key="active_warnings",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: len(d.system.get("ActiveWarningCodes") or []),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: PeblarConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        PeblarSensor(coordinator, d) for d in SENSORS if d.exists_fn(coordinator.data)
    )


class PeblarSensor(PeblarEntity, SensorEntity):
    entity_description: PeblarSensorDescription

    def __init__(self, coordinator: PeblarCoordinator, description: PeblarSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        key = self.entity_description.key
        if key == "active_errors":
            return {"codes": self.coordinator.data.system.get("ActiveErrorCodes") or []}
        if key == "active_warnings":
            return {"codes": self.coordinator.data.system.get("ActiveWarningCodes") or []}
        return None
