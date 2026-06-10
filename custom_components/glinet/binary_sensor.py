"""Binary sensors for GL-iNet component."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from .router import GLinetRouter

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    _: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up binary sensors."""
    _LOGGER.debug("Setting up GL-iNet Binary Sensors")

    router: GLinetRouter = entry.runtime_data

    entities: list[BinarySensorEntity] = []
    # The mcu (battery) data is only present on battery-powered models.
    if "mcu" in router.system_status:
        entities.append(BatteryChargingSensor(router=router))
    # Modem connectivity is only relevant on cellular models.
    if router.modem_status:
        entities.append(ModemConnectedSensor(router=router))

    async_add_entities(entities, True)


class BatteryChargingSensor(BinarySensorEntity):
    """GL-iNet battery charging binary sensor."""

    _attr_has_entity_name = True
    _attr_name = "Battery charging"
    _attr_device_class = BinarySensorDeviceClass.BATTERY_CHARGING

    def __init__(self, router: GLinetRouter) -> None:
        """Initialize the binary sensor."""
        self.router = router
        self._attr_device_info = router.device_info

    @property
    def unique_id(self) -> str:
        """Return the unique id of the binary sensor."""
        return f"glinet_sensor/{self.router.factory_mac}/system_battery_charging"

    @property
    def is_on(self) -> bool | None:
        """Return True if the battery is charging."""
        mcu = self.router.system_status.get("mcu")
        if not mcu or "charging_status" not in mcu:
            return None
        # charging_status: 0 = not charging, 1 = charging
        return bool(mcu["charging_status"] == 1)


class ModemConnectedSensor(BinarySensorEntity):
    """GL-iNet cellular modem connectivity binary sensor."""

    _attr_has_entity_name = True
    _attr_name = "Cellular connected"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, router: GLinetRouter) -> None:
        """Initialize the binary sensor."""
        self.router = router
        self._attr_device_info = router.device_info

    @property
    def unique_id(self) -> str:
        """Return the unique id of the binary sensor."""
        return f"glinet_sensor/{self.router.factory_mac}/modem_connected"

    @property
    def is_on(self) -> bool | None:
        """Return True if the modem has an active network connection."""
        network = self.router.modem_status.get("network")
        if not network or "status" not in network:
            return None
        # network.status: 0 = connected, 1 = connecting
        return bool(network["status"] == 0)
