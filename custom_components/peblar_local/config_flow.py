"""Config flow for Peblar (Local REST API)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_HOST
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import PeblarApi, PeblarAuthError, PeblarConnectionError, PeblarError
from .const import CONF_MAX_CURRENT, CONF_TOKEN, DEFAULT_MAX_CURRENT, DOMAIN

STEP_USER_SCHEMA = vol.Schema(
    {vol.Required(CONF_HOST): str, vol.Required(CONF_TOKEN): str}
)


class PeblarConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry) -> OptionsFlow:
        return PeblarOptionsFlow()

    async def _validate(self, host: str, token: str) -> dict[str, Any]:
        api = PeblarApi(async_get_clientsession(self.hass), host, token)
        await api.get_health()
        return await api.get_system()  # raises PeblarAuthError on bad token

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            token = user_input[CONF_TOKEN].strip()
            try:
                system = await self._validate(host, token)
            except PeblarAuthError:
                errors["base"] = "invalid_auth"
            except PeblarConnectionError:
                errors["base"] = "cannot_connect"
            except PeblarError:
                errors["base"] = "unknown"
            else:
                serial = system.get("ProductSn") or host
                await self.async_set_unique_id(serial)
                self._abort_if_unique_id_configured(
                    updates={CONF_HOST: host, CONF_TOKEN: token}
                )
                return self.async_create_entry(
                    title=f"Peblar {serial}",
                    data={CONF_HOST: host, CONF_TOKEN: token},
                )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(STEP_USER_SCHEMA, user_input),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            token = user_input[CONF_TOKEN].strip()
            try:
                await self._validate(entry.data[CONF_HOST], token)
            except PeblarAuthError:
                errors["base"] = "invalid_auth"
            except PeblarConnectionError:
                errors["base"] = "cannot_connect"
            except PeblarError:
                errors["base"] = "unknown"
            else:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_TOKEN: token}
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_TOKEN): str}),
            errors=errors,
        )


class PeblarOptionsFlow(OptionsFlow):
    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = self.config_entry.options.get(CONF_MAX_CURRENT, DEFAULT_MAX_CURRENT)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_MAX_CURRENT, default=current): vol.All(
                        vol.Coerce(int), vol.Range(min=6, max=32)
                    )
                }
            ),
        )
