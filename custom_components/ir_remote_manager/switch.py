"""Switch platform – replaces input_boolean helpers.

switch.ir_learning_active  → apprentissage en cours
switch.ir_code_ready       → code prêt à sauvegarder

These are primarily driven by services but the user can also toggle them
(e.g. to cancel an ongoing learning session).
"""
from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN

_SWITCH_DEFS = [
    {
        "key": "ir_learning_active",
        "state_key": "learning_active",
        "name": "IR - Apprentissage en cours",
        "icon": "mdi:record-circle-outline",
    },
    {
        "key": "ir_code_ready",
        "state_key": "code_ready",
        "name": "IR - Code pret a sauvegarder",
        "icon": "mdi:content-save-check",
    },
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([IrSwitchEntity(coordinator, **d) for d in _SWITCH_DEFS])


class IrSwitchEntity(CoordinatorEntity, SwitchEntity):
    """Switch backed by coordinator.state (in-memory, not persisted)."""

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
        self.entity_id = f"switch.{key}"

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.state.get(self._state_key, False))

    async def async_turn_on(self, **kwargs) -> None:
        self.coordinator.state[self._state_key] = True
        self.coordinator.async_update_listeners()

    async def async_turn_off(self, **kwargs) -> None:
        self.coordinator.state[self._state_key] = False
        self.coordinator.async_update_listeners()

