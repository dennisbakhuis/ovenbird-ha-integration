"""Binary sensors of the ovenbird integration: the watchdog and states."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import OvenbirdConfigEntry
from .entity import OvenbirdEntity
from .models import OvenbirdData, alarm_list, as_object

PARALLEL_UPDATES = 0


def _check_is(name: str, healthy: str) -> Callable[[OvenbirdData], bool | None]:
    """Return a reader that tells whether health check ``name`` has state ``healthy``."""

    def read(data: OvenbirdData) -> bool | None:
        """Read the check from the health answer."""
        state = data.checks.get(name)
        return None if state is None or state == "disabled" else state == healthy

    return read


def _not_ready_attributes(data: OvenbirdData) -> dict[str, Any]:
    """Describe why ovenbird is not ready."""
    failing = data.failing_checks
    reason = ", ".join(f"{name}: {state}" for name, state in failing.items()) or None
    return {
        "reason": reason,
        "failing_checks": failing,
        "live": data.health.get("live"),
        "ready": data.health.get("ready"),
    }


def _alarm_attributes(data: OvenbirdData) -> dict[str, Any]:
    """Describe the active warning and critical alarms."""
    alarms = data.problem_alarms
    return {
        "codes": [alarm.get("code") for alarm in alarms],
        "messages": [alarm.get("message") for alarm in alarms],
        "alarms": alarm_list(alarms),
        "critical": any(alarm.get("severity") == "critical" for alarm in alarms),
    }


def _publishing(data: OvenbirdData) -> bool | None:
    """Whether ovenbird sends its values to the pump."""
    control = data.control
    return None if control is None else control.get("publishing") is True


def _publishing_attributes(data: OvenbirdData) -> dict[str, Any]:
    """Why ovenbird does or does not send its values."""
    control = data.control or {}
    return {"refusals": control.get("refusals") or []}


def _away(data: OvenbirdData) -> bool | None:
    """Whether an away period is set."""
    away = data.control_part("away")
    return None if away is None else away.get("active") is True


def _away_attributes(data: OvenbirdData) -> dict[str, Any]:
    """Describe the away period."""
    away = data.control_part("away") or {}
    return {
        "phase": away.get("phase"),
        "target_temperature": away.get("target_c"),
        "until": away.get("until"),
        "comfort_from": away.get("comfort_from"),
        "paused_by": away.get("paused"),
    }


def _notification_health(data: OvenbirdData) -> dict[str, Any] | None:
    """Return the notifier's verdict, ``None`` when unknown."""
    status = data.notifications
    return None if status is None else as_object(status.get("health"))


def _notifications_failing(data: OvenbirdData) -> bool | None:
    """Whether a notification channel fails."""
    health = _notification_health(data)
    return None if health is None else health.get("state") == "failing"


def _notification_attributes(data: OvenbirdData) -> dict[str, Any]:
    """Describe the notifier's verdict."""
    health = _notification_health(data) or {}
    return {
        "state": health.get("state"),
        "reason": health.get("reason"),
        "failing_channels": health.get("failing_channels") or [],
        "pending": health.get("pending") or [],
    }


def _derived_flag(key: str) -> Callable[[OvenbirdData], bool | None]:
    """Return a reader for a boolean derived quantity of the snapshot."""

    def read(data: OvenbirdData) -> bool | None:
        """Read the derived value."""
        value = data.derived_value(key)
        return value if isinstance(value, bool) else None

    return read


@dataclass(frozen=True, kw_only=True)
class OvenbirdBinarySensorDescription(BinarySensorEntityDescription):
    """Describes an ovenbird binary sensor."""

    is_on_fn: Callable[[OvenbirdData], bool | None]
    attributes_fn: Callable[[OvenbirdData], dict[str, Any]] | None = None


BINARY_SENSORS: tuple[OvenbirdBinarySensorDescription, ...] = (
    OvenbirdBinarySensorDescription(
        key="health_problem",
        translation_key="health_problem",
        device_class=BinarySensorDeviceClass.PROBLEM,
        is_on_fn=lambda data: not data.ready,
        attributes_fn=_not_ready_attributes,
    ),
    OvenbirdBinarySensorDescription(
        key="alarm",
        translation_key="alarm",
        device_class=BinarySensorDeviceClass.PROBLEM,
        is_on_fn=lambda data: bool(data.problem_alarms),
        attributes_fn=_alarm_attributes,
    ),
    OvenbirdBinarySensorDescription(
        key="publishing",
        translation_key="publishing",
        is_on_fn=_publishing,
        attributes_fn=_publishing_attributes,
    ),
    OvenbirdBinarySensorDescription(
        key="away",
        translation_key="away",
        is_on_fn=_away,
        attributes_fn=_away_attributes,
    ),
    OvenbirdBinarySensorDescription(
        key="heishamon",
        translation_key="heishamon",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
        is_on_fn=_check_is("heishamon", "alive"),
    ),
    OvenbirdBinarySensorDescription(
        key="mqtt",
        translation_key="mqtt",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        is_on_fn=_check_is("mqtt", "connected"),
    ),
    OvenbirdBinarySensorDescription(
        key="notification_problem",
        translation_key="notification_problem",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
        is_on_fn=_notifications_failing,
        attributes_fn=_notification_attributes,
    ),
    OvenbirdBinarySensorDescription(
        key="compressor",
        translation_key="compressor",
        device_class=BinarySensorDeviceClass.RUNNING,
        entity_registry_enabled_default=False,
        is_on_fn=_derived_flag("compressor_running"),
    ),
    OvenbirdBinarySensorDescription(
        key="defrost",
        translation_key="defrost",
        entity_registry_enabled_default=False,
        is_on_fn=_derived_flag("defrost_active"),
    ),
)

CONNECTIVITY = BinarySensorEntityDescription(
    key="connectivity",
    translation_key="connectivity",
    device_class=BinarySensorDeviceClass.CONNECTIVITY,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OvenbirdConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the binary sensors of one ovenbird."""
    coordinator = entry.runtime_data
    entities: list[BinarySensorEntity] = [OvenbirdConnectivitySensor(coordinator, CONNECTIVITY)]
    entities.extend(
        OvenbirdBinarySensor(coordinator, description) for description in BINARY_SENSORS
    )
    async_add_entities(entities)


class OvenbirdConnectivitySensor(OvenbirdEntity, BinarySensorEntity):
    """On while Home Assistant can read ovenbird; stays available when it cannot."""

    @property
    def available(self) -> bool:
        """Always available, so automations can trigger on ``off``."""
        return True

    @property
    def is_on(self) -> bool:
        """Whether the last refresh read ovenbird."""
        return self.coordinator.reachable

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Since when ovenbird is unreachable and what failed last."""
        since = self.coordinator.unreachable_since
        return {
            "unreachable_since": since.isoformat() if since is not None else None,
            "problem": self.coordinator.last_problem,
        }


class OvenbirdBinarySensor(OvenbirdEntity, BinarySensorEntity):
    """A binary sensor read from the coordinator data."""

    entity_description: OvenbirdBinarySensorDescription

    @property
    def is_on(self) -> bool | None:
        """The state, ``None`` when unknown."""
        data = self.data
        return None if data is None else self.entity_description.is_on_fn(data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Extra details, when the description defines them."""
        data = self.data
        if data is None or self.entity_description.attributes_fn is None:
            return None
        return self.entity_description.attributes_fn(data)
