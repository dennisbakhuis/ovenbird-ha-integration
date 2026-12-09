"""Typed view on the API answers the coordinator collects."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.util import dt as dt_util

from .api import JsonObject
from .const import ALARM_PROBLEM_SEVERITIES

PUMP_WATER_TARGET = "main/Z1_Water_Target_Temp"
PUMP_OUTSIDE = "main/Outside_Temp"
PUMP_OUTLET = "main/Main_Outlet_Temp"
PUMP_INLET = "main/Main_Inlet_Temp"

HEALTHY_CHECK_STATES = frozenset({"connected", "alive", "disabled", "ok", "starting", "info"})


def as_object(value: Any) -> JsonObject | None:
    """Return ``value`` when it is a JSON object, otherwise ``None``."""
    return value if isinstance(value, dict) else None


def as_number(value: Any) -> float | None:
    """Return ``value`` as a float when it is a number (not a bool), otherwise ``None``."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value)


def alarm_list(alarms: list[JsonObject]) -> list[JsonObject]:
    """Return the alarm fields worth showing: code, severity, message and since."""
    return [
        {
            "code": alarm.get("code"),
            "severity": alarm.get("severity"),
            "message": alarm.get("message"),
            "since": alarm.get("since"),
        }
        for alarm in alarms
    ]


def as_time(value: Any) -> datetime | None:
    """Parse an ISO 8601 text into an aware time, ``None`` when it is not one."""
    if not isinstance(value, str):
        return None
    return dt_util.parse_datetime(value)


@dataclass(slots=True)
class OvenbirdData:
    """Everything one refresh read from ovenbird.

    Parameters
    ----------
    health
        ``GET health``.
    latest
        ``GET decisions/latest``.
    snapshot
        ``GET snapshot``.
    notifications
        ``GET notifications/status``, read less often.
    about
        ``GET system/about``, read less often.
    """

    health: JsonObject
    latest: JsonObject
    snapshot: JsonObject
    notifications: JsonObject | None = None
    about: JsonObject | None = None

    @property
    def version(self) -> str | None:
        """Version of the ovenbird service."""
        version = self.health.get("version")
        return version if isinstance(version, str) else None

    @property
    def ready(self) -> bool:
        """Whether ovenbird reports itself live and ready."""
        return self.health.get("live") is True and self.health.get("ready") is True

    @property
    def checks(self) -> dict[str, str]:
        """The health checks by name."""
        checks = as_object(self.health.get("checks")) or {}
        return {str(name): str(state) for name, state in checks.items()}

    @property
    def failing_checks(self) -> dict[str, str]:
        """The health checks whose state is not a healthy one."""
        return {
            name: state for name, state in self.checks.items() if state not in HEALTHY_CHECK_STATES
        }

    @property
    def control(self) -> JsonObject | None:
        """The control status, ``None`` without a control loop."""
        return as_object(self.latest.get("control"))

    @property
    def decision(self) -> JsonObject | None:
        """The newest decision, ``None`` before the first tick."""
        return as_object(self.latest.get("decision"))

    def control_part(self, key: str) -> JsonObject | None:
        """Return one object of the control status, such as ``boost`` or ``room``."""
        control = self.control
        return None if control is None else as_object(control.get(key))

    @property
    def alarms(self) -> list[JsonObject]:
        """The active alarms."""
        control = self.control
        alarms = control.get("alarms") if control is not None else None
        if not isinstance(alarms, list):
            return []
        return [alarm for alarm in alarms if isinstance(alarm, dict)]

    @property
    def problem_alarms(self) -> list[JsonObject]:
        """The active alarms at warning or critical level."""
        return [alarm for alarm in self.alarms if alarm.get("severity") in ALARM_PROBLEM_SEVERITIES]

    @property
    def controller_state(self) -> JsonObject | None:
        """The controller state recorded with the newest decision."""
        decision = self.decision
        record = as_object(decision.get("record")) if decision is not None else None
        return as_object(record.get("controller_state")) if record is not None else None

    def signal(self, signal_id: str) -> JsonObject | None:
        """Return one signal of the snapshot."""
        signals = as_object(self.snapshot.get("signals")) or {}
        return as_object(signals.get(signal_id))

    def signal_value(self, signal_id: str) -> float | None:
        """Return the numeric value of a signal, ``None`` when unknown or not fresh."""
        signal = self.signal(signal_id)
        if signal is None or signal.get("fresh") is False:
            return None
        return as_number(signal.get("value"))

    def derived_value(self, key: str) -> Any:
        """Return the value of a derived quantity of the snapshot."""
        derived = as_object(self.snapshot.get("derived")) or {}
        item = as_object(derived.get(key))
        return None if item is None else item.get("value")
