"""Diagnostics of the ovenbird integration."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any, Final

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_API_TOKEN, CONF_URL
from homeassistant.core import HomeAssistant

from .coordinator import OvenbirdConfigEntry

TO_REDACT: Final = {
    CONF_API_TOKEN,
    CONF_URL,
    "configuration_url",
    "actor",
    "by",
    "user",
    "server",
    "target",
    "heishamon_base",
    "timezone",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: OvenbirdConfigEntry
) -> dict[str, Any]:
    """Return the entry settings and the latest answers of ovenbird, without secrets."""
    coordinator = entry.runtime_data
    since = coordinator.unreachable_since
    data = coordinator.data
    return {
        "entry": {
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": dict(entry.options),
        },
        "watchdog": {
            "reachable": coordinator.reachable,
            "problem": coordinator.last_problem,
            "unreachable_since": since.isoformat() if since is not None else None,
        },
        "data": None if data is None else async_redact_data(asdict(data), TO_REDACT),
    }
