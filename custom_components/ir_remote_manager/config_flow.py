"""Config flow for IR Remote Manager."""
from __future__ import annotations

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult

from .const import DOMAIN


class IrRemoteManagerConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for IR Remote Manager.

    Supports both UI setup (async_step_user) and
    configuration.yaml import (async_step_import).
    Only a single instance is allowed.
    """

    VERSION = 1

    async def async_step_user(
        self, user_input: dict | None = None
    ) -> FlowResult:
        """Invoked when user adds via UI."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()

        if user_input is not None:
            return self.async_create_entry(title="IR Remote Manager", data={})

        return self.async_show_form(step_id="user")

    async def async_step_import(
        self, import_config: dict | None = None
    ) -> FlowResult:
        """Invoked when configuration.yaml contains 'ir_remote_manager:'."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title="IR Remote Manager", data={})

