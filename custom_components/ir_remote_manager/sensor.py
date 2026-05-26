"""Sensor platform – replaces the old command_line sensor."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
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
    async_add_entities([IrRemotesDbSensor(coordinator)])


class IrRemotesDbSensor(CoordinatorEntity, SensorEntity):
    """Number of stored remotes + full DB as JSON attributes.

    entity_id: sensor.ir_remotes_db  (same as the old command_line sensor)
    """

    _attr_name = "IR Remotes DB"
    _attr_unique_id = "ir_remote_manager_remotes_db"
    _attr_icon = "mdi:remote-tv"
    _attr_native_unit_of_measurement = None

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator)
        self.entity_id = "sensor.ir_remotes_db"

    @property
    def native_value(self) -> int:
        if self.coordinator.data:
            return len(self.coordinator.data.get("remotes", {}))
        return 0

    @property
    def extra_state_attributes(self) -> dict:
        if self.coordinator.data:
            return {
                "remotes": self.coordinator.data.get("remotes", {}),
                "zigbee_devices": self.coordinator.data.get("zigbee_devices", {}),
            }
        return {}

