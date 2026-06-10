"""Sensors for GL-iNet component."""

from __future__ import annotations

from datetime import datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    EntityCategory,
    UnitOfTemperature,
)
from homeassistant.util.dt import utcnow

if TYPE_CHECKING:
    from collections.abc import Callable

    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from .router import GLinetRouter

_LOGGER = logging.getLogger(__name__)


class SystemStatusEntityDescription(SensorEntityDescription, frozen_or_thawed=True):
    """Describes a GL-iNet system status sensor entity."""

    value_fn: Callable[[dict], int | float | None]
    extra_attributes_fn: Callable[[dict], dict[str, Any]] | None = None


class ModemEntityDescription(SensorEntityDescription, frozen_or_thawed=True):
    """Describes a GL-iNet cellular modem sensor entity."""

    value_fn: Callable[[dict], int | float | str | None]


# modem get_status signal.mode -> human readable network mode
NETWORK_MODES: dict[int, str] = {
    2: "2G",
    3: "3G",
    4: "4G",
    5: "5G",
    41: "4G+",
}


def _signal(modem: dict) -> dict:
    """Return the modem's signal sub-dict, empty if not registered."""
    return (modem.get("simcard") or {}).get("signal") or {}


def _network_mode(modem: dict) -> str | None:
    """Return the human readable network mode, if known."""
    mode = _signal(modem).get("mode")
    return NETWORK_MODES.get(mode) if isinstance(mode, int) else None


SYSTEM_SENSORS: list[SystemStatusEntityDescription] = [
    SystemStatusEntityDescription(
        key="cpu_temp",
        name="CPU temperature",
        has_entity_name=True,
        icon="mdi:thermometer",
        entity_category=EntityCategory.DIAGNOSTIC,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda system_status: (
            (cpu := system_status.get("cpu")) and cpu.get("temperature")
        ),
    ),
    SystemStatusEntityDescription(
        key="load_avg1",
        name="Load avg (1m)",
        has_entity_name=True,
        icon="mdi:cpu-64-bit",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda system_status: (
            (la := system_status.get("load_average")) and isinstance(la, list) and la[0]
        )
        or None,
    ),
    SystemStatusEntityDescription(
        key="load_avg5",
        name="Load avg (5m)",
        has_entity_name=True,
        icon="mdi:cpu-64-bit",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda system_status: (
            (la := system_status.get("load_average"))
            and isinstance(la, list)
            and len(la) > 1
            and la[1]
        )
        or None,
    ),
    SystemStatusEntityDescription(
        key="load_avg15",
        name="Load avg (15m)",
        has_entity_name=True,
        icon="mdi:cpu-64-bit",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda system_status: (
            (la := system_status.get("load_average"))
            and isinstance(la, list)
            and len(la) > 2
            and la[2]
        )
        or None,
    ),
    SystemStatusEntityDescription(
        key="memory_use",
        name="Memory usage",
        has_entity_name=True,
        icon="mdi:memory",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        native_unit_of_measurement=PERCENTAGE,
        value_fn=lambda system_status: (
            (memory_total := system_status.get("memory_total", 0)) > 0
            and (memory_free := system_status.get("memory_free", 0)) >= 0
            and (mu := 100 * (1 - memory_free / memory_total))
            and isinstance(mu, float)
            and 0 <= mu <= 100
            and mu
        )
        or None,
        extra_attributes_fn=lambda system_status: {
            "memory_total": system_status.get("memory_total"),
            "memory_free": system_status.get("memory_free"),
        },
    ),
    SystemStatusEntityDescription(
        key="flash_use",
        name="Flash usage",
        has_entity_name=True,
        icon="mdi:harddisk",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        native_unit_of_measurement=PERCENTAGE,
        value_fn=lambda system_status: (
            (flash_total := system_status.get("flash_total", 0)) > 0
            and (flash_free := system_status.get("flash_free", 0)) >= 0
            and (fu := 100 * (1 - flash_free / flash_total))
            and isinstance(fu, float)
            and 0 <= fu <= 100
            and fu
        )
        or None,
        extra_attributes_fn=lambda system_status: {
            "flash_total": system_status.get("flash_total"),
            "flash_free": system_status.get("flash_free"),
        },
    ),
    SystemStatusEntityDescription(
        key="battery_level",
        name="Battery",
        has_entity_name=True,
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda system_status: (
            (mcu := system_status.get("mcu")) and mcu.get("charge_percent")
        ),
    ),
    SystemStatusEntityDescription(
        key="battery_temp",
        name="Battery temperature",
        has_entity_name=True,
        icon="mdi:thermometer",
        entity_category=EntityCategory.DIAGNOSTIC,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda system_status: (
            (mcu := system_status.get("mcu")) and mcu.get("temperature")
        ),
    ),
    SystemStatusEntityDescription(
        key="battery_charge_cycles",
        name="Battery charge cycles",
        has_entity_name=True,
        icon="mdi:battery-sync",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=0,
        value_fn=lambda system_status: (
            (mcu := system_status.get("mcu")) and mcu.get("charge_cnt")
        ),
    ),
]


MODEM_SENSORS: list[ModemEntityDescription] = [
    ModemEntityDescription(
        key="cellular_network_mode",
        name="Cellular network mode",
        has_entity_name=True,
        icon="mdi:antenna",
        device_class=SensorDeviceClass.ENUM,
        options=list(NETWORK_MODES.values()),
        value_fn=_network_mode,
    ),
    ModemEntityDescription(
        key="cellular_operator",
        name="Cellular operator",
        has_entity_name=True,
        icon="mdi:sim",
        value_fn=lambda modem: (modem.get("simcard") or {}).get("carrier"),
    ),
    ModemEntityDescription(
        key="cellular_rssi",
        name="Cellular signal strength",
        has_entity_name=True,
        entity_category=EntityCategory.DIAGNOSTIC,
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda modem: _signal(modem).get("rssi"),
    ),
    ModemEntityDescription(
        key="cellular_rsrp",
        name="Cellular RSRP",
        has_entity_name=True,
        entity_category=EntityCategory.DIAGNOSTIC,
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda modem: _signal(modem).get("rsrp"),
    ),
    ModemEntityDescription(
        key="cellular_rsrq",
        name="Cellular RSRQ",
        has_entity_name=True,
        entity_category=EntityCategory.DIAGNOSTIC,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda modem: _signal(modem).get("rsrq"),
    ),
    ModemEntityDescription(
        key="cellular_sinr",
        name="Cellular SINR",
        has_entity_name=True,
        entity_category=EntityCategory.DIAGNOSTIC,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda modem: _signal(modem).get("sinr"),
    ),
]


async def async_setup_entry(
    _: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up sensors."""
    _LOGGER.debug("Setting up GL-iNet Sensors")

    router: GLinetRouter = entry.runtime_data
    sensors: list[SensorEntity] = [
        SystemStatusSensor(router=router, entity_description=description)
        for description in SYSTEM_SENSORS
    ]
    # Special case for uptime as it requires additional data processing
    sensors.append(
        SystemUptimeSensor(
            router=router,
            entity_description=SystemStatusEntityDescription(
                key="uptime",
                name="Uptime",
                has_entity_name=True,
                icon="mdi:clock",
                device_class=SensorDeviceClass.TIMESTAMP,
                entity_category=EntityCategory.DIAGNOSTIC,
                value_fn=lambda a: None,
            ),
        )
    )

    # Drop sensors with no value on this model (e.g. battery sensors on
    # mains-powered routers). Filter rather than mutate while iterating.
    sensors = [sensor for sensor in sensors if sensor.native_value is not None]

    # Modem sensors are added whenever a cellular modem is present, even if no
    # SIM is currently registered, so they appear (unavailable) until it is.
    if router.modem_status:
        sensors.extend(
            ModemSensor(router=router, entity_description=description)
            for description in MODEM_SENSORS
        )

    async_add_entities(sensors, True)


def _uptime_calculation(seconds_uptime: float, last_value: datetime | None) -> datetime:
    """Calculate uptime with deviation."""
    delta_uptime: datetime = utcnow() - timedelta(seconds=seconds_uptime)

    if not last_value or abs((delta_uptime - last_value).total_seconds()) > 15:
        return delta_uptime

    return last_value


class GliSensorBase(SensorEntity):
    """GL-iNet sensor base class."""

    def __init__(
        self,
        router: GLinetRouter,
        entity_description: SystemStatusEntityDescription,
    ) -> None:
        """Initialize the sensor class."""
        self.router = router
        self.entity_description: SystemStatusEntityDescription = entity_description
        self._attr_device_info = router.device_info

    @property
    def unique_id(self) -> str:
        """Return the unique id of the switch."""
        return f"glinet_sensor/{self.router.factory_mac}/system_{self.entity_description.key}"

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return the state attributes."""
        if self.entity_description.extra_attributes_fn is None:
            return None
        return self.entity_description.extra_attributes_fn(self.router.system_status)


class SystemStatusSensor(GliSensorBase):
    """GL-iNet system status sensor class."""

    @property
    def native_value(self) -> int | float | None:
        """Return the native value of the sensor."""
        return self.entity_description.value_fn(self.router.system_status)


class ModemSensor(SensorEntity):
    """GL-iNet cellular modem sensor class."""

    def __init__(
        self,
        router: GLinetRouter,
        entity_description: ModemEntityDescription,
    ) -> None:
        """Initialize the modem sensor class."""
        self.router = router
        self.entity_description: ModemEntityDescription = entity_description
        self._attr_device_info = router.device_info

    @property
    def unique_id(self) -> str:
        """Return the unique id of the sensor."""
        return f"glinet_sensor/{self.router.factory_mac}/modem_{self.entity_description.key}"

    @property
    def native_value(self) -> int | float | str | None:
        """Return the native value of the sensor."""
        return self.entity_description.value_fn(self.router.modem_status)


class SystemUptimeSensor(GliSensorBase):
    """GL-iNet system uptime sensor class."""

    _current_value: datetime | None = None

    @property
    def native_value(self) -> datetime | None:
        """Return the native value of the sensor."""
        self._current_value = _uptime_calculation(
            self.router.system_status["uptime"], self._current_value
        )
        return self._current_value
