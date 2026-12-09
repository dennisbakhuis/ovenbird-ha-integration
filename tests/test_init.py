"""Tests of the setup, the coordinator, the watchdog and the repair issues."""

from __future__ import annotations

from datetime import timedelta

import aiohttp
from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.ovenbird.const import DOMAIN

from .conftest import ENTRY_ID, FakeOvenbird, state_of

CONNECTION = "binary_sensor.ovenbird_connection"
HEALTH = "binary_sensor.ovenbird_health"
SETPOINT = "sensor.ovenbird_water_setpoint"
UNREACHABLE_ISSUE = f"unreachable_{ENTRY_ID}"
API_ISSUE = f"unsupported_api_version_{ENTRY_ID}"


async def _tick(hass: HomeAssistant, freezer: FrozenDateTimeFactory, seconds: float = 30) -> None:
    """Move the clock forward and let the coordinator poll."""
    freezer.tick(timedelta(seconds=seconds))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_setup_and_unload(
    hass: HomeAssistant, setup_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> None:
    """The entry loads, reads the fast and slow endpoints once, and unloads."""
    assert setup_entry.state is ConfigEntryState.LOADED
    assert len(fake_api.calls("GET", "health")) == 1
    assert len(fake_api.calls("GET", "notifications/status")) == 1
    assert len(fake_api.calls("GET", "system/about")) == 1
    assert state_of(hass, CONNECTION).state == STATE_ON
    assert await hass.config_entries.async_unload(setup_entry.entry_id)
    assert setup_entry.state is ConfigEntryState.NOT_LOADED


async def test_device(
    hass: HomeAssistant,
    setup_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
) -> None:
    """One service device carries the ovenbird version and links to its UI."""
    device = device_registry.async_get_device_by_identifier((DOMAIN, ENTRY_ID), ENTRY_ID)
    assert device is not None
    assert device.name == "ovenbird"
    assert device.sw_version == "0.6.2"
    assert device.configuration_url == "http://ovenbird.local:8080"
    assert device.entry_type is dr.DeviceEntryType.SERVICE


async def test_device_version_follows_upgrade(
    hass: HomeAssistant,
    setup_entry: MockConfigEntry,
    fake_api: FakeOvenbird,
    device_registry: dr.DeviceRegistry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """An ovenbird upgrade updates the device version without a reload."""
    fake_api.body("GET", "health")["version"] = "0.7.0"
    await _tick(hass, freezer)
    device = device_registry.async_get_device_by_identifier((DOMAIN, ENTRY_ID), ENTRY_ID)
    assert device is not None
    assert device.sw_version == "0.7.0"


async def test_polls_slow_endpoints_less_often(
    hass: HomeAssistant,
    setup_entry: MockConfigEntry,
    fake_api: FakeOvenbird,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Three requests per cycle; notifications and about every five minutes."""
    before = fake_api.count()
    await _tick(hass, freezer)
    assert fake_api.count() - before == 3
    for _ in range(10):
        await _tick(hass, freezer)
    assert len(fake_api.calls("GET", "health")) == 12
    assert len(fake_api.calls("GET", "notifications/status")) == 2
    assert len(fake_api.calls("GET", "system/about")) == 2


async def test_unreachable_watchdog_and_issue(
    hass: HomeAssistant,
    setup_entry: MockConfigEntry,
    fake_api: FakeOvenbird,
    freezer: FrozenDateTimeFactory,
    issue_registry: ir.IssueRegistry,
) -> None:
    """Connectivity turns off but stays available; an issue opens after 15 minutes."""
    fake_api.fail_all(aiohttp.ClientConnectionError("refused"))
    await _tick(hass, freezer)
    state = state_of(hass, CONNECTION)
    assert state.state == STATE_OFF
    assert state.attributes["problem"] == "cannot_connect"
    assert state.attributes["unreachable_since"] is not None
    assert state_of(hass, SETPOINT).state == STATE_UNAVAILABLE
    assert state_of(hass, HEALTH).state == STATE_UNAVAILABLE
    assert issue_registry.async_get_issue(DOMAIN, UNREACHABLE_ISSUE) is None
    for _ in range(31):
        await _tick(hass, freezer)
    issue = issue_registry.async_get_issue(DOMAIN, UNREACHABLE_ISSUE)
    assert issue is not None
    assert issue.translation_key == "unreachable"
    assert issue.translation_placeholders == {
        "title": "ovenbird",
        "url": "http://ovenbird.local:8080",
        "minutes": "15",
    }
    fake_api.restore()
    await _tick(hass, freezer)
    state = state_of(hass, CONNECTION)
    assert state.state == STATE_ON
    assert state.attributes["unreachable_since"] is None
    assert state.attributes["problem"] is None
    assert state_of(hass, SETPOINT).state == "32.0"
    assert issue_registry.async_get_issue(DOMAIN, UNREACHABLE_ISSUE) is None


async def test_setup_while_unreachable_keeps_watchdog(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    fake_api: FakeOvenbird,
    freezer: FrozenDateTimeFactory,
) -> None:
    """ovenbird down at start still loads the entry with the watchdog off."""
    fake_api.fail_all(TimeoutError())
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.state is ConfigEntryState.LOADED
    assert state_of(hass, CONNECTION).state == STATE_OFF
    assert state_of(hass, SETPOINT).state == STATE_UNAVAILABLE
    fake_api.restore()
    await _tick(hass, freezer)
    assert state_of(hass, CONNECTION).state == STATE_ON
    assert state_of(hass, SETPOINT).state == "32.0"


async def test_unhealthy(
    hass: HomeAssistant,
    setup_entry: MockConfigEntry,
    fake_api: FakeOvenbird,
    freezer: FrozenDateTimeFactory,
) -> None:
    """ovenbird reachable but not ready turns the health problem on with the reason."""
    health = fake_api.body("GET", "health")
    health["ready"] = False
    health["checks"]["mqtt"] = "disconnected"
    health["checks"]["history"] = "ok"
    await _tick(hass, freezer)
    assert state_of(hass, CONNECTION).state == STATE_ON
    state = state_of(hass, HEALTH)
    assert state.state == STATE_ON
    assert state.attributes["reason"] == "mqtt: disconnected"
    assert state.attributes["failing_checks"] == {"mqtt": "disconnected"}
    assert state.attributes["ready"] is False


async def test_auth_failure_starts_reauth(
    hass: HomeAssistant,
    setup_entry: MockConfigEntry,
    fake_api: FakeOvenbird,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A refused token during polling starts the reauthentication flow."""
    fake_api.set("GET", "decisions/latest", {"detail": "authentication required"}, status=401)
    await _tick(hass, freezer)
    flows = hass.config_entries.flow.async_progress()
    assert [flow["context"]["source"] for flow in flows] == [SOURCE_REAUTH]
    state = state_of(hass, CONNECTION)
    assert state.state == STATE_OFF
    assert state.attributes["problem"] == "auth_failed"


async def test_auth_failure_at_setup(
    hass: HomeAssistant, config_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> None:
    """A refused token at start fails the setup into reauthentication."""
    fake_api.set("GET", "decisions/latest", {"detail": "authentication required"}, status=401)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert [flow["context"]["source"] for flow in flows] == [SOURCE_REAUTH]


async def test_lockout_waits(
    hass: HomeAssistant,
    setup_entry: MockConfigEntry,
    fake_api: FakeOvenbird,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A lockout fails the update and is reported as the problem."""
    fake_api.set(
        "GET",
        "health",
        {"detail": "too many failed logins"},
        status=429,
        headers={"Retry-After": "120"},
    )
    await _tick(hass, freezer)
    coordinator = setup_entry.runtime_data
    assert coordinator.last_update_success is False
    assert coordinator.last_problem == "locked_out"
    assert state_of(hass, CONNECTION).state == STATE_OFF


async def test_api_error(
    hass: HomeAssistant,
    setup_entry: MockConfigEntry,
    fake_api: FakeOvenbird,
    freezer: FrozenDateTimeFactory,
    issue_registry: ir.IssueRegistry,
) -> None:
    """A server error fails the update without counting as unreachable."""
    fake_api.set("GET", "snapshot", None, status=500)
    await _tick(hass, freezer)
    coordinator = setup_entry.runtime_data
    assert coordinator.last_problem == "api_error"
    assert coordinator.unreachable_since is None
    assert state_of(hass, CONNECTION).state == STATE_OFF


async def test_unsupported_api_version_while_running(
    hass: HomeAssistant,
    setup_entry: MockConfigEntry,
    fake_api: FakeOvenbird,
    freezer: FrozenDateTimeFactory,
    issue_registry: ir.IssueRegistry,
) -> None:
    """A changed API version opens an issue and stops the readings until it is fixed."""
    fake_api.body("GET", "health")["api_version"] = 2
    await _tick(hass, freezer)
    issue = issue_registry.async_get_issue(DOMAIN, API_ISSUE)
    assert issue is not None
    assert issue.severity is ir.IssueSeverity.ERROR
    assert issue.translation_placeholders == {
        "title": "ovenbird",
        "api_version": "2",
        "supported": "1",
    }
    assert state_of(hass, SETPOINT).state == STATE_UNAVAILABLE
    assert setup_entry.runtime_data.last_problem == "unsupported_api_version"
    fake_api.body("GET", "health")["api_version"] = 1
    await _tick(hass, freezer)
    assert issue_registry.async_get_issue(DOMAIN, API_ISSUE) is None
    assert state_of(hass, SETPOINT).state == "32.0"


async def test_unsupported_api_version_at_setup(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    fake_api: FakeOvenbird,
    issue_registry: ir.IssueRegistry,
) -> None:
    """An unsupported API version at start fails the setup and opens an issue."""
    fake_api.body("GET", "health")["api_version"] = None
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.state is ConfigEntryState.SETUP_ERROR
    assert issue_registry.async_get_issue(DOMAIN, API_ISSUE) is not None


async def test_remove_entry_clears_issues(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    fake_api: FakeOvenbird,
    issue_registry: ir.IssueRegistry,
) -> None:
    """Removing the entry closes its repair issues."""
    fake_api.body("GET", "health")["api_version"] = 3
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert issue_registry.async_get_issue(DOMAIN, API_ISSUE) is not None
    await hass.config_entries.async_remove(config_entry.entry_id)
    await hass.async_block_till_done()
    assert issue_registry.async_get_issue(DOMAIN, API_ISSUE) is None
