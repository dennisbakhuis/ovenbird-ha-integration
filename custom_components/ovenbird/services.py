"""Actions of the ovenbird integration: what the operate token may do, with parameters."""

from __future__ import annotations

from collections.abc import Callable, Coroutine
from datetime import datetime, timedelta
from typing import Any, Final

import probatio
from homeassistant.const import ATTR_CONFIG_ENTRY_ID
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import service
from homeassistant.util import dt as dt_util

from .button import async_send_test_notification
from .calls import async_call
from .const import DOMAIN
from .coordinator import OvenbirdConfigEntry, OvenbirdCoordinator
from .switch import async_pause, async_resume

SERVICE_PAUSE: Final = "pause"
SERVICE_RESUME: Final = "resume"
SERVICE_START_BOOST: Final = "start_boost"
SERVICE_END_BOOST: Final = "end_boost"
SERVICE_SET_AWAY: Final = "set_away"
SERVICE_END_AWAY: Final = "end_away"
SERVICE_SET_WOOD_STOVE: Final = "set_wood_stove"
SERVICE_SEND_TEST_NOTIFICATION: Final = "send_test_notification"

ATTR_REASON: Final = "reason"
ATTR_OFFSET: Final = "offset"
ATTR_TARGET_TEMPERATURE: Final = "target_temperature"
ATTR_DURATION: Final = "duration"
ATTR_UNTIL: Final = "until"
ATTR_COMFORT_LEAD: Final = "comfort_lead"
ATTR_ACTIVE: Final = "active"

MAX_REASON_LENGTH: Final = 200

ENTRY_FIELD: Final = {probatio.Optional(ATTR_CONFIG_ENTRY_ID): cv.string}

PLAIN_SCHEMA: Final = probatio.Schema(ENTRY_FIELD)
PAUSE_SCHEMA: Final = probatio.Schema(
    {
        **ENTRY_FIELD,
        probatio.Optional(ATTR_REASON): probatio.All(
            cv.string, probatio.Length(max=MAX_REASON_LENGTH)
        ),
    }
)
START_BOOST_SCHEMA: Final = probatio.Schema(
    {
        **ENTRY_FIELD,
        probatio.Optional(ATTR_OFFSET): probatio.All(
            probatio.Coerce(float), probatio.Range(min=-3, max=2)
        ),
        probatio.Optional(ATTR_TARGET_TEMPERATURE): probatio.Coerce(float),
        probatio.Optional(ATTR_DURATION): cv.positive_time_period,
        probatio.Optional(ATTR_UNTIL): cv.datetime,
    }
)
SET_AWAY_SCHEMA: Final = probatio.Schema(
    {
        **ENTRY_FIELD,
        probatio.Required(ATTR_UNTIL): cv.datetime,
        probatio.Optional(ATTR_TARGET_TEMPERATURE): probatio.All(
            probatio.Coerce(float), probatio.Range(min=10, max=20)
        ),
        probatio.Optional(ATTR_COMFORT_LEAD): cv.time_period,
    }
)
SET_WOOD_STOVE_SCHEMA: Final = probatio.Schema(
    {
        **ENTRY_FIELD,
        probatio.Required(ATTR_ACTIVE): cv.boolean,
        probatio.Optional(ATTR_UNTIL): cv.datetime,
    }
)


def _coordinator(call: ServiceCall) -> OvenbirdCoordinator:
    """Return the coordinator of the entry the call names, or of the only entry."""
    entry: OvenbirdConfigEntry = service.async_get_config_entry(
        call.hass, DOMAIN, call.data.get(ATTR_CONFIG_ENTRY_ID)
    )
    return entry.runtime_data


def _as_utc(value: datetime | None) -> datetime | None:
    """Return a time in UTC; a naive time is read in the Home Assistant time zone."""
    return None if value is None else dt_util.as_utc(value)


def _seconds(value: timedelta | None) -> float | None:
    """Return a duration in seconds."""
    return None if value is None else value.total_seconds()


def _only_one(call: ServiceCall, first: str, second: str) -> None:
    """Refuse a call that sets two fields that exclude each other.

    Raises
    ------
    ServiceValidationError
        When both fields are set.
    """
    if first in call.data and second in call.data:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="exclusive_fields",
            translation_placeholders={"first": first, "second": second},
        )


async def _pause(call: ServiceCall) -> None:
    """Pause control."""
    await async_pause(_coordinator(call), call.data.get(ATTR_REASON))


async def _resume(call: ServiceCall) -> None:
    """Resume control."""
    await async_resume(_coordinator(call))


async def _start_boost(call: ServiceCall) -> None:
    """Start a boost with the given target and length."""
    _only_one(call, ATTR_OFFSET, ATTR_TARGET_TEMPERATURE)
    _only_one(call, ATTR_DURATION, ATTR_UNTIL)
    coordinator = _coordinator(call)
    client = coordinator.client
    await async_call(
        coordinator,
        lambda: client.start_boost(
            offset_k=call.data.get(ATTR_OFFSET),
            target_c=call.data.get(ATTR_TARGET_TEMPERATURE),
            duration_s=_seconds(call.data.get(ATTR_DURATION)),
            until=_as_utc(call.data.get(ATTR_UNTIL)),
        ),
    )


async def _end_boost(call: ServiceCall) -> None:
    """End the boost."""
    coordinator = _coordinator(call)
    await async_call(coordinator, coordinator.client.end_boost)


async def _set_away(call: ServiceCall) -> None:
    """Set an away period."""
    coordinator = _coordinator(call)
    client = coordinator.client
    until = dt_util.as_utc(call.data[ATTR_UNTIL])
    await async_call(
        coordinator,
        lambda: client.set_away(
            until=until,
            target_c=call.data.get(ATTR_TARGET_TEMPERATURE),
            comfort_lead_s=_seconds(call.data.get(ATTR_COMFORT_LEAD)),
        ),
    )


async def _end_away(call: ServiceCall) -> None:
    """End the away period."""
    coordinator = _coordinator(call)
    await async_call(coordinator, coordinator.client.end_away)


async def _set_wood_stove(call: ServiceCall) -> None:
    """Start or stop wood-stove mode."""
    coordinator = _coordinator(call)
    client = coordinator.client
    await async_call(
        coordinator,
        lambda: client.wood_stove(
            on=call.data[ATTR_ACTIVE], until=_as_utc(call.data.get(ATTR_UNTIL))
        ),
    )


async def _send_test_notification(call: ServiceCall) -> None:
    """Send a test notification."""
    await async_send_test_notification(_coordinator(call))


SERVICES: Final[
    tuple[tuple[str, Callable[[ServiceCall], Coroutine[Any, Any, None]], probatio.Schema], ...]
] = (
    (SERVICE_PAUSE, _pause, PAUSE_SCHEMA),
    (SERVICE_RESUME, _resume, PLAIN_SCHEMA),
    (SERVICE_START_BOOST, _start_boost, START_BOOST_SCHEMA),
    (SERVICE_END_BOOST, _end_boost, PLAIN_SCHEMA),
    (SERVICE_SET_AWAY, _set_away, SET_AWAY_SCHEMA),
    (SERVICE_END_AWAY, _end_away, PLAIN_SCHEMA),
    (SERVICE_SET_WOOD_STOVE, _set_wood_stove, SET_WOOD_STOVE_SCHEMA),
    (SERVICE_SEND_TEST_NOTIFICATION, _send_test_notification, PLAIN_SCHEMA),
)


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions of the integration."""
    for name, handler, schema in SERVICES:
        hass.services.async_register(DOMAIN, name, handler, schema=schema)
