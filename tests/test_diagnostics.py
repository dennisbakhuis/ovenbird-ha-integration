"""Tests of the diagnostics and their redaction."""

from __future__ import annotations

import json

import aiohttp
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ovenbird.diagnostics import async_get_config_entry_diagnostics

from .conftest import TOKEN, FakeOvenbird

REDACTED = "**REDACTED**"


async def test_diagnostics_redact_secrets(
    hass: HomeAssistant, setup_entry: MockConfigEntry
) -> None:
    """The token, the URL, actors, hosts and targets never leave in diagnostics."""
    result = await async_get_config_entry_diagnostics(hass, setup_entry)
    text = json.dumps(result)
    assert TOKEN not in text
    assert "ovenbird.local" not in text
    assert "ntfy.example.test" not in text
    assert result["entry"]["data"]["api_token"] == REDACTED
    assert result["entry"]["data"]["url"] == REDACTED
    assert result["entry"]["data"]["verify_ssl"] is True
    assert result["watchdog"] == {"reachable": True, "problem": None, "unreachable_since": None}
    data = result["data"]
    assert data["health"]["version"] == "0.6.2"
    assert data["about"]["connections"]["mqtt"]["heishamon_base"] == REDACTED
    assert data["notifications"]["channels"]["ntfy"]["server"] == REDACTED
    assert data["latest"]["decision"]["setpoint"] == 32


async def test_diagnostics_while_unreachable(
    hass: HomeAssistant, config_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> None:
    """Diagnostics work before the first good read."""
    fake_api.fail_all(aiohttp.ClientConnectionError())
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    result = await async_get_config_entry_diagnostics(hass, config_entry)
    assert result["data"] is None
    assert result["watchdog"]["reachable"] is False
    assert result["watchdog"]["problem"] == "cannot_connect"
    assert result["watchdog"]["unreachable_since"] is not None
