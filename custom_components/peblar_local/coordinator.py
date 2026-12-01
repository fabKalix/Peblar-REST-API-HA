"""Data update coordinator for Peblar."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import PeblarApi, PeblarAuthError, PeblarError
from .const import ACCESS_MODE_READ_WRITE, DOMAIN, LOGGER, MIN_CHARGE_CURRENT, SCAN_INTERVAL_SECONDS

type PeblarConfigEntry = ConfigEntry[PeblarCoordinator]


@dataclass
class PeblarData:
    """Snapshot of all endpoints."""

    health: dict[str, Any] = field(default_factory=dict)
    system: dict[str, Any] = field(default_factory=dict)
    ev: dict[str, Any] = field(default_factory=dict)
    meter: dict[str, Any] = field(default_factory=dict)

    @property
    def writable(self) -> bool:
        return self.health.get("AccessMode") == ACCESS_MODE_READ_WRITE


class PeblarCoordinator(DataUpdateCoordinator[PeblarData]):
    """Polls the charger."""

    config_entry: PeblarConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: PeblarConfigEntry, api: PeblarApi
    ) -> None:
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=SCAN_INTERVAL_SECONDS),
        )
        self.api = api
        # Remembered so the "charging" switch can resume at the previous limit.
        self.last_charge_limit_ma: int | None = None

    async def _async_update_data(self) -> PeblarData:
        try:
            # Sequential on purpose: the API is rate limited (5 req/s, shared).
            data = PeblarData(
                health=await self.api.get_health(),
                system=await self.api.get_system(),
                ev=await self.api.get_ev_interface(),
                meter=await self.api.get_meter(),
            )
        except PeblarAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except PeblarError as err:
            raise UpdateFailed(str(err)) from err

        limit = data.ev.get("ChargeCurrentLimit")
        if isinstance(limit, int) and limit >= MIN_CHARGE_CURRENT * 1000:
            self.last_charge_limit_ma = limit
        return data

    async def async_set_ev(self, **fields: Any) -> None:
        """PATCH /evinterface and refresh."""
        await self.api.patch_ev_interface(**fields)
        await self.async_request_refresh()
