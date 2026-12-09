"""Sensors of the ovenbird integration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfPower, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType

from .coordinator import OvenbirdConfigEntry
from .entity import OvenbirdEntity
from .models import (
    PUMP_INLET,
    PUMP_OUTLET,
    PUMP_OUTSIDE,
    PUMP_WATER_TARGET,
    OvenbirdData,
    alarm_list,
    as_number,
    as_object,
    as_time,
)

PARALLEL_UPDATES = 0

CONTROL_MODES = ["auto", "shadow", "paused", "manual", "off"]
DECISION_REASONS = [
    "curve",
    "room_feedback",
    "start_ramp",
    "cycling_protect",
    "defrost_freeze",
    "dhw_freeze",
    "room_stale",
    "room_implausible",
    "heishamon_dead",
    "mode_mismatch",
    "mode_unknown",
    "mode_off",
    "inputs_missing",
    "safety_clamp",
    "deadband_hold",
    "dwell_hold",
    "override",
    "override_missing",
    "plan_preheat",
    "plan_setback",
    "pump_duty_heat",
    "pump_duty_idle",
    "quiet_schedule",
    "quiet_start",
    "stove",
    "room_target",
    "away",
    "summer",
]
NOTIFICATION_STATES = ["ok", "untested", "failing", "not_configured"]


def _control_mode(data: OvenbirdData) -> str | None:
    """Return the mode ovenbird runs in, with ``paused`` for a paused installation."""
    control = data.control
    if control is None:
        return None
    mode = "paused" if control.get("paused") is True else control.get("mode")
    return mode if mode in CONTROL_MODES else None


def _control_mode_attributes(data: OvenbirdData) -> dict[str, Any]:
    """Describe the control mode."""
    control = data.control or {}
    return {
        "effective_mode": control.get("mode"),
        "configured_mode": control.get("configured_mode"),
        "publishing": control.get("publishing"),
        "refusals": control.get("refusals") or [],
        "reset_pending": control.get("reset_pending"),
        "releasing": control.get("releasing"),
    }


def _decision_value(key: str) -> Callable[[OvenbirdData], float | None]:
    """Return a reader for a number of the newest decision."""

    def read(data: OvenbirdData) -> float | None:
        """Read the number from the decision."""
        decision = data.decision
        return None if decision is None else as_number(decision.get(key))

    return read


def _decision_reason(data: OvenbirdData) -> str | None:
    """Return the reason code of the newest decision, ``None`` for an unknown code."""
    decision = data.decision
    reason = None if decision is None else decision.get("reason")
    return reason if reason in DECISION_REASONS else None


def _decision_attributes(data: OvenbirdData) -> dict[str, Any]:
    """Explain the newest decision."""
    decision = data.decision or {}
    return {
        "code": decision.get("reason"),
        "note": decision.get("note"),
        "ladder": decision.get("ladder"),
        "at": decision.get("at"),
    }


def _decision_time(data: OvenbirdData) -> datetime | None:
    """When ovenbird made its newest decision."""
    decision = data.decision
    return None if decision is None else as_time(decision.get("at"))


def _signal(signal_id: str) -> Callable[[OvenbirdData], float | None]:
    """Return a reader for a fresh numeric signal of the snapshot."""

    def read(data: OvenbirdData) -> float | None:
        """Read the signal."""
        return data.signal_value(signal_id)

    return read


def _room_temperature(data: OvenbirdData) -> float | None:
    """Return the room temperature ovenbird uses."""
    room = data.control_part("room")
    return None if room is None else as_number(room.get("value"))


def _room_attributes(data: OvenbirdData) -> dict[str, Any]:
    """Whether the room value is fresh and trusted."""
    room = data.control_part("room") or {}
    return {"fresh": room.get("fresh"), "plausible": room.get("plausible")}


def _room_target(data: OvenbirdData) -> float | None:
    """Return the room target the controller used at its newest decision."""
    state = data.controller_state
    return None if state is None else as_number(state.get("room_target_c"))


def _heat_delivered(data: OvenbirdData) -> float | None:
    """Space heating power from the snapshot."""
    return as_number(data.derived_value("heat_delivered_w"))


def _alarm_count(data: OvenbirdData) -> int:
    """Count the active alarms of any level."""
    return len(data.alarms)


def _alarm_count_attributes(data: OvenbirdData) -> dict[str, Any]:
    """All active alarms."""
    return {"alarms": alarm_list(data.alarms)}


def _version(data: OvenbirdData) -> str | None:
    """Return the ovenbird version."""
    return data.version


def _boost_end(data: OvenbirdData) -> datetime | None:
    """When the running boost ends."""
    boost = data.control_part("boost")
    if boost is None or boost.get("active") is not True:
        return None
    request = as_object(boost.get("request")) or {}
    return as_time(request.get("until"))


def _boost_attributes(data: OvenbirdData) -> dict[str, Any]:
    """Describe the boost."""
    boost = data.control_part("boost") or {}
    return {
        "target_temperature": boost.get("target_c"),
        "shift": boost.get("shift_k"),
        "remaining_s": boost.get("remaining_s"),
        "paused_by": boost.get("paused"),
    }


def _away_end(data: OvenbirdData) -> datetime | None:
    """When the away period ends."""
    away = data.control_part("away")
    if away is None or away.get("active") is not True:
        return None
    return as_time(away.get("until"))


def _notification_state(data: OvenbirdData) -> str | None:
    """Return the notifier's verdict."""
    status = data.notifications
    health = None if status is None else as_object(status.get("health"))
    state = None if health is None else health.get("state")
    return state if state in NOTIFICATION_STATES else None


def _started_at(data: OvenbirdData) -> datetime | None:
    """When the ovenbird service started."""
    about = data.about
    return None if about is None else as_time(about.get("started_at"))


@dataclass(frozen=True, kw_only=True)
class OvenbirdSensorDescription(SensorEntityDescription):
    """Describes an ovenbird sensor."""

    value_fn: Callable[[OvenbirdData], StateType | datetime]
    attributes_fn: Callable[[OvenbirdData], dict[str, Any]] | None = None


def _temperature(
    key: str,
    value_fn: Callable[[OvenbirdData], float | None],
    *,
    enabled: bool = True,
    attributes_fn: Callable[[OvenbirdData], dict[str, Any]] | None = None,
) -> OvenbirdSensorDescription:
    """Describe a temperature sensor in °C."""
    return OvenbirdSensorDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=1,
        entity_registry_enabled_default=enabled,
        value_fn=value_fn,
        attributes_fn=attributes_fn,
    )


SENSORS: tuple[OvenbirdSensorDescription, ...] = (
    OvenbirdSensorDescription(
        key="control_mode",
        translation_key="control_mode",
        device_class=SensorDeviceClass.ENUM,
        options=CONTROL_MODES,
        value_fn=_control_mode,
        attributes_fn=_control_mode_attributes,
    ),
    _temperature("water_setpoint", _decision_value("setpoint")),
    _temperature("pump_water_target", _signal(PUMP_WATER_TARGET)),
    _temperature("room_temperature", _room_temperature, attributes_fn=_room_attributes),
    _temperature("room_target", _room_target),
    _temperature("outside_temperature", _signal(PUMP_OUTSIDE)),
    _temperature("outlet_temperature", _signal(PUMP_OUTLET), enabled=False),
    _temperature("inlet_temperature", _signal(PUMP_INLET), enabled=False),
    OvenbirdSensorDescription(
        key="heat_delivered",
        translation_key="heat_delivered",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=0,
        entity_registry_enabled_default=False,
        value_fn=_heat_delivered,
    ),
    OvenbirdSensorDescription(
        key="decision_reason",
        translation_key="decision_reason",
        device_class=SensorDeviceClass.ENUM,
        options=DECISION_REASONS,
        value_fn=_decision_reason,
        attributes_fn=_decision_attributes,
    ),
    OvenbirdSensorDescription(
        key="active_alarms",
        translation_key="active_alarms",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_alarm_count,
        attributes_fn=_alarm_count_attributes,
    ),
    OvenbirdSensorDescription(
        key="boost_end",
        translation_key="boost_end",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=_boost_end,
        attributes_fn=_boost_attributes,
    ),
    OvenbirdSensorDescription(
        key="away_end",
        translation_key="away_end",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=_away_end,
    ),
    OvenbirdSensorDescription(
        key="last_decision",
        translation_key="last_decision",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_decision_time,
    ),
    OvenbirdSensorDescription(
        key="version",
        translation_key="version",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_version,
    ),
    OvenbirdSensorDescription(
        key="notification_status",
        translation_key="notification_status",
        device_class=SensorDeviceClass.ENUM,
        options=NOTIFICATION_STATES,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_notification_state,
    ),
    OvenbirdSensorDescription(
        key="started_at",
        translation_key="started_at",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=_started_at,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OvenbirdConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors of one ovenbird."""
    coordinator = entry.runtime_data
    async_add_entities(OvenbirdSensor(coordinator, description) for description in SENSORS)


class OvenbirdSensor(OvenbirdEntity, SensorEntity):
    """A sensor read from the coordinator data."""

    entity_description: OvenbirdSensorDescription

    @property
    def native_value(self) -> StateType | datetime:
        """The state, ``None`` when unknown."""
        data = self.data
        return None if data is None else self.entity_description.value_fn(data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Extra details, when the description defines them."""
        data = self.data
        if data is None or self.entity_description.attributes_fn is None:
            return None
        return self.entity_description.attributes_fn(data)
