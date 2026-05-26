"""Text platform – replaces all input_text helpers."""
from __future__ import annotations

from homeassistant.components.text import TextEntity, TextMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN

# Each dict maps to one text entity.
# 'key'       → final entity_id suffix  (text.<key>)
# 'state_key' → coordinator.state key
_TEXT_DEFS = [
    {
        "key": "ir_new_remote_name",
        "state_key": "new_remote_name",
        "name": "IR - Nom nouvelle telecommande",
        "icon": "mdi:remote",
    },
    {
        "key": "ir_new_button_name",
        "state_key": "new_button_name",
        "name": "IR - Nom du bouton",
        "icon": "mdi:gesture-tap-button",
    },
    {
        "key": "ir_config_new_zigbee_label",
        "state_key": "new_zigbee_label",
        "name": "IR - Nom affichage appareil Z2M",
        "icon": "mdi:tag-text",
    },
    {
        "key": "ir_config_new_zigbee",
        "state_key": "new_zigbee_id",
        "name": "IR - ID Zigbee de l'appareil (ex: 0x8c65a3...)",
        "icon": "mdi:wifi-plus",
    },
    {
        "key": "ir_status",
        "state_key": "status",
        "name": "IR - Statut",
        "icon": "mdi:information-outline",
    },
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([IrTextEntity(coordinator, **d) for d in _TEXT_DEFS])


class IrTextEntity(CoordinatorEntity, TextEntity):
    """Generic text entity backed by coordinator.state."""

    _attr_mode = TextMode.TEXT
    _attr_native_min = 0
    _attr_native_max = 255

    def __init__(
        self,
        coordinator,
        key: str,
        state_key: str,
        name: str,
        icon: str | None = None,
    ) -> None:
        super().__init__(coordinator)
        self._state_key = state_key
        self._attr_name = name
        self._attr_unique_id = f"ir_remote_manager_{key}"
        self._attr_icon = icon
        # Preserve exact entity_id so Lovelace / automations need minimal changes
        self.entity_id = f"text.{key}"

    @property
    def native_value(self) -> str:
        return self.coordinator.state.get(self._state_key, "")

    async def async_set_value(self, value: str) -> None:
        self.coordinator.state[self._state_key] = value
        self.coordinator.async_update_listeners()

