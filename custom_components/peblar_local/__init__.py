"""Peblar (Local REST API) integration."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady, HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import PeblarApi, PeblarAuthError, PeblarError
from .const import CONF_TOKEN, DOMAIN
from .coordinator import PeblarConfigEntry, PeblarCoordinator

PLATFORMS = [Platform.BINARY_SENSOR, Platform.NUMBER, Platform.SENSOR, Platform.SWITCH]

SERVICE_AUTHORIZE = "authorize_charge_session"
SERVICE_SCHEMA = vol.Schema(
    {
        vol.Required("config_entry_id"): cv.string,
        vol.Exclusive("token", "who"): cv.string,
        vol.Exclusive("name", "who"): cv.string,
    }
)


async def async_setup_entry(hass: HomeAssistant, entry: PeblarConfigEntry) -> bool:
    api = PeblarApi(
        async_get_clientsession(hass), entry.data[CONF_HOST], entry.data[CONF_TOKEN]
    )
    coordinator = PeblarCoordinator(hass, entry, api)
    try:
        await coordinator.async_config_entry_first_refresh()
    except ConfigEntryAuthFailed:
        raise
    except Exception as err:  # noqa: BLE001
        raise ConfigEntryNotReady(str(err)) from err

    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    if not hass.services.has_service(DOMAIN, SERVICE_AUTHORIZE):

        async def _authorize(call: ServiceCall) -> None:
            target = hass.config_entries.async_get_entry(call.data["config_entry_id"])
            if target is None or target.domain != DOMAIN or not hasattr(target, "runtime_data"):
                raise HomeAssistantError("Unknown Peblar config entry")
            try:
                await target.runtime_data.api.authorize_charge_session(
                    token=call.data.get("token"), name=call.data.get("name")
                )
            except (PeblarError, ValueError) as err:
                raise HomeAssistantError(str(err)) from err
            await target.runtime_data.async_request_refresh()

        hass.services.async_register(DOMAIN, SERVICE_AUTHORIZE, _authorize, SERVICE_SCHEMA)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PeblarConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_reload(hass: HomeAssistant, entry: PeblarConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
