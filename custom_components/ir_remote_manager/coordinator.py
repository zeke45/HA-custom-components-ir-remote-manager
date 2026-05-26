"""DataUpdateCoordinator for IR Remote Manager."""
from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import DEFAULT_STATUS, DOMAIN

_LOGGER = logging.getLogger(__name__)


class IrCoordinator(DataUpdateCoordinator):
    """Central coordinator: holds the JSON database + in-memory UI state.

    coordinator.data  → dict loaded from ir_codes.json  (remotes, zigbee_devices)
    coordinator.state → dict of transient UI / service state
    """

    def __init__(self, hass, store) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=30),
        )
        self.store = store

        # In-memory state shared by all entity platforms and services
        self.state: dict = {
            "learning_active": False,
            "code_ready": False,
            "status": DEFAULT_STATUS,
            "learned_code": None,
            # select entity values
            "selected_remote": "---",
            "selected_button": "---",
            "send_selected_remote": "---",
            "send_selected_button": "---",
            "learn_device": "---",
            "send_device": "---",
            "delete_device": "---",
            # text entity values
            "new_remote_name": "",
            "new_button_name": "",
            "new_zigbee_label": "",
            "new_zigbee_id": "",
        }

    async def _async_update_data(self) -> dict:
        """Fetch the latest db from disk."""
        return await self.store.async_load()

