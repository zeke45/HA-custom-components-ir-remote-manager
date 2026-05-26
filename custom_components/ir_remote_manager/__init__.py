"""IR Remote Manager – integration entry point.

Replaces:
  - command_line sensor       → sensor.ir_remotes_db
  - all shell_command.ir_*    → services ir_remote_manager.*
  - all input_text/select/boolean helpers → text.* / select.* / switch.*
  - ir_sync_sensor / ir_sync_buttons automations → handled by coordinator
  - ir_capture_on_state_change automation → handled by start_learning service
  - all script.ir_* scripts  → services ir_remote_manager.*

Data file: /config/ir_codes.json
"""
from __future__ import annotations

import asyncio
import copy
import json
import logging

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, callback

from .const import DOMAIN, PLATFORMS
from .coordinator import IrCoordinator
from .store import IrStore

_LOGGER = logging.getLogger(__name__)

# Allow   ir_remote_manager: in configuration.yaml (no options required)
CONFIG_SCHEMA = vol.Schema({DOMAIN: vol.Schema({})}, extra=vol.ALLOW_EXTRA)

_LEARN_TIMEOUT = 20  # seconds


# ── Setup ─────────────────────────────────────────────────────────────────────

async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Import from configuration.yaml if present."""
    if DOMAIN in config:
        if not hass.config_entries.async_entries(DOMAIN):
            hass.async_create_task(
                hass.config_entries.flow.async_init(
                    DOMAIN,
                    context={"source": config_entries.SOURCE_IMPORT},
                    data=config.get(DOMAIN, {}),
                )
            )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up IR Remote Manager from a config entry."""
    store = IrStore(hass)
    coordinator = IrCoordinator(hass, store)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # ── Service helpers ───────────────────────────────────────────────────────

    def _get(call: ServiceCall, key: str, fallback: str = "") -> str:
        return call.data.get(key) or coordinator.state.get(key, fallback)

    async def _save_and_refresh(db: dict) -> None:
        await store.async_save(db)
        await coordinator.async_refresh()  # reloads data + notifies all entities

    # ── ir_remote_manager.reload ──────────────────────────────────────────────

    async def svc_reload(call: ServiceCall) -> None:
        """Reload ir_codes.json from disk."""
        await coordinator.async_refresh()

    # ── ir_remote_manager.create_remote ──────────────────────────────────────

    async def svc_create_remote(call: ServiceCall) -> None:
        name = (call.data.get("name") or coordinator.state.get("new_remote_name", "")).strip()
        if not name:
            _LOGGER.warning("create_remote: no name provided")
            return
        db = copy.deepcopy(coordinator.data)
        db["remotes"].setdefault(name, {})
        coordinator.state["new_remote_name"] = ""
        await _save_and_refresh(db)

    # ── ir_remote_manager.delete_remote ──────────────────────────────────────

    async def svc_delete_remote(call: ServiceCall) -> None:
        name = (
            call.data.get("remote_name")
            or coordinator.state.get("selected_remote", "---")
        )
        if name == "---":
            return
        db = copy.deepcopy(coordinator.data)
        db["remotes"].pop(name, None)
        if coordinator.state["selected_remote"] == name:
            coordinator.state["selected_remote"] = "---"
            coordinator.state["selected_button"] = "---"
        await _save_and_refresh(db)

    # ── ir_remote_manager.save_button ────────────────────────────────────────

    async def svc_save_button(call: ServiceCall) -> None:
        remote = call.data.get("remote") or coordinator.state.get("selected_remote", "---")
        button = (call.data.get("button") or coordinator.state.get("new_button_name", "")).strip()
        code = call.data.get("code") or coordinator.state.get("learned_code")
        if remote == "---" or not button or not code:
            _LOGGER.warning("save_button: remote/button/code missing")
            return
        db = copy.deepcopy(coordinator.data)
        db["remotes"].setdefault(remote, {})[button] = code
        coordinator.state.update(
            {
                "new_button_name": "",
                "learned_code": None,
                "code_ready": False,
                "learning_active": False,
                "status": "Code sauvegardé !",
            }
        )
        await _save_and_refresh(db)

    # ── ir_remote_manager.delete_button ──────────────────────────────────────

    async def svc_delete_button(call: ServiceCall) -> None:
        remote = call.data.get("remote") or coordinator.state.get("selected_remote", "---")
        button = call.data.get("button") or coordinator.state.get("selected_button", "---")
        if remote == "---" or button == "---":
            return
        db = copy.deepcopy(coordinator.data)
        db["remotes"].get(remote, {}).pop(button, None)
        coordinator.state["selected_button"] = "---"
        await _save_and_refresh(db)

    # ── ir_remote_manager.add_zigbee ─────────────────────────────────────────

    async def svc_add_zigbee(call: ServiceCall) -> None:
        label = (call.data.get("label") or coordinator.state.get("new_zigbee_label", "")).strip()
        zigbee_id = (call.data.get("zigbee_id") or coordinator.state.get("new_zigbee_id", "")).strip()
        if not label or not zigbee_id:
            _LOGGER.warning("add_zigbee: label or zigbee_id missing")
            return
        db = copy.deepcopy(coordinator.data)
        db["zigbee_devices"].pop("---", None)
        db["zigbee_devices"][label] = zigbee_id
        coordinator.state["new_zigbee_label"] = ""
        coordinator.state["new_zigbee_id"] = ""
        await _save_and_refresh(db)

    # ── ir_remote_manager.del_zigbee ─────────────────────────────────────────

    async def svc_del_zigbee(call: ServiceCall) -> None:
        label = call.data.get("label") or coordinator.state.get("delete_device", "---")
        if label == "---":
            return
        db = copy.deepcopy(coordinator.data)
        db["zigbee_devices"].pop(label, None)
        if not db["zigbee_devices"]:
            db["zigbee_devices"] = {}
        await _save_and_refresh(db)

    # ── ir_remote_manager.start_learning ─────────────────────────────────────

    async def svc_start_learning(call: ServiceCall) -> None:
        """Activate Z2M IR learning mode and wait for a code (max 20 s).

        Replaces: script.ir_start_learning + automation ir_capture_on_state_change
        """
        device_label = coordinator.state.get("learn_device", "---")
        db = coordinator.data or {}
        device_id = db.get("zigbee_devices", {}).get(device_label)

        if not device_id or device_label == "---":
            coordinator.state["status"] = "Erreur : aucun device sélectionné"
            coordinator.async_update_listeners()
            return

        coordinator.state.update(
            {
                "code_ready": False,
                "learned_code": None,
                "learning_active": True,
                "status": "Appuyez sur la télécommande, attente de code...",
            }
        )
        coordinator.async_update_listeners()

        target_sensor = f"sensor.{device_id}_learned_ir_code"
        learn_switch = f"switch.{device_id}_learn_ir_code"
        done_event = asyncio.Event()

        # Register listener BEFORE activating learning so we can't miss the event
        @callback
        def _on_state_changed(event) -> None:  # type: ignore[no-untyped-def]
            if event.data.get("entity_id") != target_sensor:
                return
            new_state = event.data.get("new_state")
            if new_state and new_state.state not in ("", "unknown", "unavailable"):
                coordinator.state.update(
                    {
                        "learned_code": new_state.state,
                        "code_ready": True,
                        "learning_active": False,
                        "status": "Code capturé !",
                    }
                )
                done_event.set()

        unsub = hass.bus.async_listen("state_changed", _on_state_changed)

        try:
            # Activate Z2M learning mode
            await hass.services.async_call(
                "switch", "turn_on", {"entity_id": learn_switch}, blocking=False
            )
            await asyncio.wait_for(done_event.wait(), timeout=_LEARN_TIMEOUT)
        except asyncio.TimeoutError:
            coordinator.state.update(
                {
                    "learning_active": False,
                    "status": "Timeout apprentissage IR",
                }
            )
        finally:
            unsub()

        coordinator.async_update_listeners()

    # ── ir_remote_manager.save_learned_code ──────────────────────────────────

    async def svc_save_learned_code(call: ServiceCall) -> None:
        """Save the last captured IR code. Alias of save_button."""
        await svc_save_button(call)

    # ── ir_remote_manager.learn_and_save ─────────────────────────────────────

    async def svc_learn_and_save(call: ServiceCall) -> None:
        """Start learning then save automatically if a code is captured."""
        await svc_start_learning(call)
        if coordinator.state.get("code_ready"):
            await svc_save_button(call)

    # ── ir_remote_manager.send_code ──────────────────────────────────────────

    async def svc_send_code(call: ServiceCall) -> None:
        """Send a stored IR code via MQTT to a Z2M device."""
        remote = call.data.get("remote") or coordinator.state.get("send_selected_remote", "---")
        button = call.data.get("button") or coordinator.state.get("send_selected_button", "---")
        device_label = call.data.get("device") or coordinator.state.get("send_device", "---")

        db = coordinator.data or {}
        device_id = db.get("zigbee_devices", {}).get(device_label)
        code = db.get("remotes", {}).get(remote, {}).get(button)

        if code and device_id:
            await hass.services.async_call(
                "mqtt",
                "publish",
                {
                    "topic": f"zigbee2mqtt/{device_id}/set",
                    "payload": json.dumps({"ir_code_to_send": code}),
                },
                blocking=True,
            )
            coordinator.state["status"] = "Code envoyé !"
        else:
            coordinator.state["status"] = "Erreur : Code ou device introuvable"

        coordinator.async_update_listeners()

    # ── Register all services (guard: only once per HA instance) ─────────────

    _SERVICES: dict[str, tuple] = {
        "reload": (svc_reload, vol.Schema({})),
        "create_remote": (
            svc_create_remote,
            vol.Schema({vol.Optional("name"): str}),
        ),
        "delete_remote": (
            svc_delete_remote,
            vol.Schema({vol.Optional("remote_name"): str}),
        ),
        "save_button": (
            svc_save_button,
            vol.Schema(
                {
                    vol.Optional("remote"): str,
                    vol.Optional("button"): str,
                    vol.Optional("code"): str,
                }
            ),
        ),
        "delete_button": (
            svc_delete_button,
            vol.Schema(
                {
                    vol.Optional("remote"): str,
                    vol.Optional("button"): str,
                }
            ),
        ),
        "add_zigbee": (
            svc_add_zigbee,
            vol.Schema(
                {
                    vol.Optional("label"): str,
                    vol.Optional("zigbee_id"): str,
                }
            ),
        ),
        "del_zigbee": (
            svc_del_zigbee,
            vol.Schema({vol.Optional("label"): str}),
        ),
        "start_learning": (svc_start_learning, vol.Schema({})),
        "save_learned_code": (
            svc_save_learned_code,
            vol.Schema(
                {
                    vol.Optional("remote"): str,
                    vol.Optional("button"): str,
                    vol.Optional("code"): str,
                }
            ),
        ),
        "learn_and_save": (svc_learn_and_save, vol.Schema({})),
        "send_code": (
            svc_send_code,
            vol.Schema(
                {
                    vol.Optional("remote"): str,
                    vol.Optional("button"): str,
                    vol.Optional("device"): str,
                }
            ),
        ),
    }

    for name, (handler, schema) in _SERVICES.items():
        if not hass.services.has_service(DOMAIN, name):
            hass.services.async_register(DOMAIN, name, handler, schema=schema)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        # Remove services when the last entry is unloaded
        if not hass.data[DOMAIN]:
            for svc in [
                "reload", "create_remote", "delete_remote", "save_button",
                "delete_button", "add_zigbee", "del_zigbee", "start_learning",
                "save_learned_code", "learn_and_save", "send_code",
            ]:
                hass.services.async_remove(DOMAIN, svc)
    return unloaded

