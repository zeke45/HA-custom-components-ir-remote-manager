"""Select platform – replaces all input_select helpers.

Options are computed live from coordinator.data so they always reflect
the current ir_codes.json content without any YAML automation.
"""
from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            IrSelectRemote(coordinator, learn=True),
            IrSelectRemote(coordinator, learn=False),
            IrSelectButton(coordinator, learn=True),
            IrSelectButton(coordinator, learn=False),
            IrSelectDevice(coordinator, mode="learn"),
            IrSelectDevice(coordinator, mode="send"),
            IrSelectDevice(coordinator, mode="delete"),
        ]
    )


# ── helpers ───────────────────────────────────────────────────────────────────

def _remote_options(coordinator) -> list[str]:
    remotes = coordinator.data.get("remotes", {}) if coordinator.data else {}
    return ["---"] + [k for k in remotes if k != "---"]


def _button_options(coordinator, remote_key: str) -> list[str]:
    remote = coordinator.state.get(remote_key, "---")
    remotes = coordinator.data.get("remotes", {}) if coordinator.data else {}
    if remote != "---" and remote in remotes:
        return ["---"] + [k for k in remotes[remote] if k != "---"]
    return ["---"]


def _device_options(coordinator) -> list[str]:
    devs = coordinator.data.get("zigbee_devices", {}) if coordinator.data else {}
    return list(devs.keys()) if devs else ["---"]


def _safe_current(value: str, options: list[str]) -> str:
    return value if value in options else (options[0] if options else "---")


# ── Remote select (learn + send) ──────────────────────────────────────────────

class IrSelectRemote(CoordinatorEntity, SelectEntity):
    """Telecommande selectionnée (learn/send)."""

    _attr_icon = "mdi:remote-tv"

    def __init__(self, coordinator, learn: bool) -> None:
        super().__init__(coordinator)
        self._learn = learn
        if learn:
            self._state_key = "selected_remote"
            self._btn_state_key = "selected_button"
            key = "ir_selected_remote"
            self._attr_name = "IR - Telecommande selectionnee"
        else:
            self._state_key = "send_selected_remote"
            self._btn_state_key = "send_selected_button"
            key = "ir_send_selected_remote"
            self._attr_name = "IR - Telecommande selectionnee (envoi)"
        self._attr_unique_id = f"ir_remote_manager_{key}"
        self.entity_id = f"select.{key}"

    @property
    def options(self) -> list[str]:
        return _remote_options(self.coordinator)

    @property
    def current_option(self) -> str:
        return _safe_current(
            self.coordinator.state.get(self._state_key, "---"), self.options
        )

    async def async_select_option(self, option: str) -> None:
        self.coordinator.state[self._state_key] = option
        # Reset associated button selection when remote changes
        self.coordinator.state[self._btn_state_key] = "---"
        self.coordinator.async_update_listeners()


# ── Button select (learn + send) ──────────────────────────────────────────────

class IrSelectButton(CoordinatorEntity, SelectEntity):
    """Bouton selectionné (learn/send). Options depend on the selected remote."""

    _attr_icon = "mdi:gesture-tap-button"

    def __init__(self, coordinator, learn: bool) -> None:
        super().__init__(coordinator)
        self._learn = learn
        if learn:
            self._remote_key = "selected_remote"
            self._state_key = "selected_button"
            key = "ir_selected_button"
            self._attr_name = "IR - Bouton selectionne"
        else:
            self._remote_key = "send_selected_remote"
            self._state_key = "send_selected_button"
            key = "ir_send_selected_button"
            self._attr_name = "IR - Bouton selectionne (envoi)"
        self._attr_unique_id = f"ir_remote_manager_{key}"
        self.entity_id = f"select.{key}"

    @property
    def options(self) -> list[str]:
        return _button_options(self.coordinator, self._remote_key)

    @property
    def current_option(self) -> str:
        return _safe_current(
            self.coordinator.state.get(self._state_key, "---"), self.options
        )

    async def async_select_option(self, option: str) -> None:
        self.coordinator.state[self._state_key] = option
        self.coordinator.async_update_listeners()


# ── Device select (learn / send / delete) ─────────────────────────────────────

class IrSelectDevice(CoordinatorEntity, SelectEntity):
    """Appareil Z2M (learn/send/delete)."""

    _attr_icon = "mdi:wifi"

    def __init__(self, coordinator, mode: str) -> None:
        super().__init__(coordinator)
        self._mode = mode
        if mode == "learn":
            self._state_key = "learn_device"
            key = "ir_learn_device"
            self._attr_name = "IR - Device Z2M apprentissage"
        elif mode == "send":
            self._state_key = "send_device"
            key = "ir_send_device"
            self._attr_name = "IR - Device Z2M envoi"
        else:
            self._state_key = "delete_device"
            key = "ir_delete_device"
            self._attr_name = "IR - Device Z2M a supprimer"
        self._attr_unique_id = f"ir_remote_manager_{key}"
        self.entity_id = f"select.{key}"

    @property
    def options(self) -> list[str]:
        return _device_options(self.coordinator)

    @property
    def current_option(self) -> str:
        return _safe_current(
            self.coordinator.state.get(self._state_key, "---"), self.options
        )

    async def async_select_option(self, option: str) -> None:
        self.coordinator.state[self._state_key] = option
        self.coordinator.async_update_listeners()

