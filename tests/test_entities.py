"""Tests of every entity value, read from recorded ovenbird answers and variants of them."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import (
    ATTR_DEVICE_CLASS,
    ATTR_UNIT_OF_MEASUREMENT,
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    EntityCategory,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from .conftest import ENTRY_ID, FakeOvenbird, load_fixture

CRITICAL_ALARM = {
    "code": "low_flow",
    "severity": "critical",
    "message": "Pump_Flow 3.0 l/min with the compressor running (minimum 8.0 l/min)",
    "since": "2026-11-02T03:00:00Z",
    "detail": {},
}
INFO_ALARM = {
    "code": "heishamon_restarted",
    "severity": "info",
    "message": "HeishaMon restarted",
    "since": "2026-11-02T02:00:00Z",
    "detail": {},
}

EXPECTED_ENTITIES: dict[str, tuple[str, str | None, bool]] = {
    "binary_sensor.ovenbird_connection": ("connectivity", "connectivity", True),
    "binary_sensor.ovenbird_health": ("health_problem", "problem", True),
    "binary_sensor.ovenbird_alarm": ("alarm", "problem", True),
    "binary_sensor.ovenbird_sending_to_pump": ("publishing", None, True),
    "binary_sensor.ovenbird_away": ("away", None, True),
    "binary_sensor.ovenbird_heishamon": ("heishamon", "connectivity", True),
    "binary_sensor.ovenbird_mqtt_broker": ("mqtt", "connectivity", False),
    "binary_sensor.ovenbird_notifications": ("notification_problem", "problem", True),
    "binary_sensor.ovenbird_compressor": ("compressor", "running", False),
    "binary_sensor.ovenbird_defrost": ("defrost", None, False),
    "sensor.ovenbird_control_mode": ("control_mode", "enum", True),
    "sensor.ovenbird_water_setpoint": ("water_setpoint", "temperature", True),
    "sensor.ovenbird_pump_water_target": ("pump_water_target", "temperature", True),
    "sensor.ovenbird_room_temperature": ("room_temperature", "temperature", True),
    "sensor.ovenbird_room_target": ("room_target", "temperature", True),
    "sensor.ovenbird_outside_temperature": ("outside_temperature", "temperature", True),
    "sensor.ovenbird_outlet_temperature": ("outlet_temperature", "temperature", False),
    "sensor.ovenbird_inlet_temperature": ("inlet_temperature", "temperature", False),
    "sensor.ovenbird_heat_delivered": ("heat_delivered", "power", False),
    "sensor.ovenbird_decision_reason": ("decision_reason", "enum", True),
    "sensor.ovenbird_active_alarms": ("active_alarms", None, True),
    "sensor.ovenbird_boost_ends": ("boost_end", "timestamp", True),
    "sensor.ovenbird_away_ends": ("away_end", "timestamp", True),
    "sensor.ovenbird_last_decision": ("last_decision", "timestamp", True),
    "sensor.ovenbird_version": ("version", None, True),
    "sensor.ovenbird_notification_status": ("notification_status", "enum", True),
    "sensor.ovenbird_started": ("started_at", "timestamp", False),
    "switch.ovenbird_boost": ("boost", None, True),
    "switch.ovenbird_wood_stove_mode": ("wood_stove", None, True),
    "button.ovenbird_pause_control": ("pause", None, True),
    "button.ovenbird_send_test_notification": ("test_notification", None, True),
}
DIAGNOSTIC = {
    "heishamon",
    "mqtt",
    "notification_problem",
    "last_decision",
    "version",
    "notification_status",
    "started_at",
    "test_notification",
}


@pytest.fixture
async def loaded(
    hass: HomeAssistant,
    all_entities_enabled: None,
    config_entry: MockConfigEntry,
    fake_api: FakeOvenbird,
) -> FakeOvenbird:
    """Set up the entry with every entity enabled and return the fake API."""
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return fake_api


async def _refresh(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Let the coordinator poll again, slow endpoints included."""
    freezer.tick(timedelta(minutes=6))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


def _state(hass: HomeAssistant, entity_id: str) -> Any:
    """Return the state object of an entity, failing when it is missing."""
    state = hass.states.get(entity_id)
    assert state is not None, entity_id
    return state


async def test_registry(
    hass: HomeAssistant, config_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> None:
    """Every entity has its unique id, translation key, category and default enablement."""
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    registry = er.async_get(hass)
    entries = er.async_entries_for_config_entry(registry, ENTRY_ID)
    assert {entry.entity_id for entry in entries} == set(EXPECTED_ENTITIES)
    for entity_id, (key, _device_class, enabled) in EXPECTED_ENTITIES.items():
        entry = registry.async_get(entity_id)
        assert entry is not None
        assert entry.unique_id == f"{ENTRY_ID}_{key}"
        assert entry.translation_key == key
        assert (entry.disabled_by is None) is enabled, entity_id
        expected_category = EntityCategory.DIAGNOSTIC if key in DIAGNOSTIC else None
        assert entry.entity_category == expected_category, entity_id


async def test_device_classes(hass: HomeAssistant, loaded: FakeOvenbird) -> None:
    """Every entity reports its device class."""
    for entity_id, (_key, device_class, _enabled) in EXPECTED_ENTITIES.items():
        assert _state(hass, entity_id).attributes.get(ATTR_DEVICE_CLASS) == device_class


async def test_recorded_values(hass: HomeAssistant, loaded: FakeOvenbird) -> None:
    """The recorded answers give these states."""
    expected = {
        "binary_sensor.ovenbird_connection": STATE_ON,
        "binary_sensor.ovenbird_health": STATE_OFF,
        "binary_sensor.ovenbird_alarm": STATE_OFF,
        "binary_sensor.ovenbird_sending_to_pump": STATE_ON,
        "binary_sensor.ovenbird_away": STATE_OFF,
        "binary_sensor.ovenbird_heishamon": STATE_ON,
        "binary_sensor.ovenbird_mqtt_broker": STATE_ON,
        "binary_sensor.ovenbird_notifications": STATE_OFF,
        "binary_sensor.ovenbird_compressor": STATE_ON,
        "binary_sensor.ovenbird_defrost": STATE_OFF,
        "sensor.ovenbird_control_mode": "auto",
        "sensor.ovenbird_water_setpoint": "32.0",
        "sensor.ovenbird_pump_water_target": "30.0",
        "sensor.ovenbird_room_temperature": STATE_UNKNOWN,
        "sensor.ovenbird_room_target": STATE_UNKNOWN,
        "sensor.ovenbird_outside_temperature": "3.0",
        "sensor.ovenbird_outlet_temperature": "30.5",
        "sensor.ovenbird_inlet_temperature": "27.0",
        "sensor.ovenbird_heat_delivered": STATE_UNKNOWN,
        "sensor.ovenbird_decision_reason": "curve",
        "sensor.ovenbird_active_alarms": "0",
        "sensor.ovenbird_boost_ends": STATE_UNKNOWN,
        "sensor.ovenbird_away_ends": STATE_UNKNOWN,
        "sensor.ovenbird_last_decision": "2026-11-02T03:19:00+00:00",
        "sensor.ovenbird_version": "0.6.2",
        "sensor.ovenbird_notification_status": "untested",
        "sensor.ovenbird_started": "2026-11-02T03:20:00+00:00",
        "switch.ovenbird_boost": STATE_OFF,
        "switch.ovenbird_wood_stove_mode": STATE_OFF,
        "button.ovenbird_pause_control": STATE_UNKNOWN,
        "button.ovenbird_send_test_notification": STATE_UNKNOWN,
    }
    for entity_id, value in expected.items():
        assert _state(hass, entity_id).state == value, entity_id
    assert (
        _state(hass, "sensor.ovenbird_water_setpoint").attributes[ATTR_UNIT_OF_MEASUREMENT] == "°C"
    )
    assert (
        _state(hass, "sensor.ovenbird_heat_delivered").attributes[ATTR_UNIT_OF_MEASUREMENT] == "W"
    )


async def test_recorded_attributes(hass: HomeAssistant, loaded: FakeOvenbird) -> None:
    """The recorded answers give these attributes."""
    mode = _state(hass, "sensor.ovenbird_control_mode").attributes
    assert mode["configured_mode"] == "auto"
    assert mode["effective_mode"] == "auto"
    assert mode["publishing"] is True
    assert mode["refusals"] == []
    reason = _state(hass, "sensor.ovenbird_decision_reason").attributes
    assert reason["code"] == "curve"
    assert reason["ladder"] == "curve_only"
    assert reason["note"].startswith("No usable room temperature")
    health = _state(hass, "binary_sensor.ovenbird_health").attributes
    assert health["failing_checks"] == {"history": "error"}
    room = _state(hass, "sensor.ovenbird_room_temperature").attributes
    assert room["fresh"] is False
    notifications = _state(hass, "binary_sensor.ovenbird_notifications").attributes
    assert notifications["state"] == "untested"
    boost = _state(hass, "switch.ovenbird_boost").attributes
    assert boost["default_offset"] == 1.0
    assert boost["default_duration_s"] == 7200.0
    stove = _state(hass, "switch.ovenbird_wood_stove_mode").attributes
    assert stove["automatic"] is True


async def test_alarms(
    hass: HomeAssistant, loaded: FakeOvenbird, freezer: FrozenDateTimeFactory
) -> None:
    """A critical alarm turns the alarm problem on; an info alarm only counts."""
    loaded.body("GET", "decisions/latest")["control"]["alarms"] = [CRITICAL_ALARM, INFO_ALARM]
    await _refresh(hass, freezer)
    alarm = _state(hass, "binary_sensor.ovenbird_alarm")
    assert alarm.state == STATE_ON
    assert alarm.attributes["codes"] == ["low_flow"]
    assert alarm.attributes["messages"] == [CRITICAL_ALARM["message"]]
    assert alarm.attributes["critical"] is True
    assert alarm.attributes["alarms"] == [
        {
            "code": "low_flow",
            "severity": "critical",
            "message": CRITICAL_ALARM["message"],
            "since": "2026-11-02T03:00:00Z",
        }
    ]
    count = _state(hass, "sensor.ovenbird_active_alarms")
    assert count.state == "2"
    assert [item["code"] for item in count.attributes["alarms"]] == [
        "low_flow",
        "heishamon_restarted",
    ]
    loaded.body("GET", "decisions/latest")["control"]["alarms"] = [INFO_ALARM, "junk"]
    await _refresh(hass, freezer)
    assert _state(hass, "binary_sensor.ovenbird_alarm").state == STATE_OFF
    assert _state(hass, "sensor.ovenbird_active_alarms").state == "1"


async def test_paused_and_away_and_boost(
    hass: HomeAssistant, loaded: FakeOvenbird, freezer: FrozenDateTimeFactory
) -> None:
    """A paused installation with an away period and a boost shows all three."""
    latest = loaded.body("GET", "decisions/latest")
    latest["control"] = load_fixture("pause")["control"]
    latest["control"]["away"] = load_fixture("away_put")["away"]
    latest["control"]["boost"] = load_fixture("boost_post")["boost"]
    latest["decision"]["reason"] = "away"
    latest["decision"]["record"]["controller_state"]["room_target_c"] = 16.0
    latest["control"]["room"]["value"] = 19.4
    latest["control"]["room"]["fresh"] = True
    await _refresh(hass, freezer)
    mode = _state(hass, "sensor.ovenbird_control_mode")
    assert mode.state == "paused"
    assert mode.attributes["effective_mode"] == "shadow"
    assert mode.attributes["refusals"] == ["control is paused"]
    publishing = _state(hass, "binary_sensor.ovenbird_sending_to_pump")
    assert publishing.state == STATE_OFF
    assert publishing.attributes["refusals"] == ["control is paused"]
    away = _state(hass, "binary_sensor.ovenbird_away")
    assert away.state == STATE_ON
    assert away.attributes["phase"] == "away"
    assert away.attributes["target_temperature"] == 16.0
    assert away.attributes["until"] == "2026-11-05T18:00:00Z"
    assert _state(hass, "sensor.ovenbird_away_ends").state == "2026-11-05T18:00:00+00:00"
    assert _state(hass, "switch.ovenbird_boost").state == STATE_ON
    boost_end = _state(hass, "sensor.ovenbird_boost_ends")
    assert boost_end.state == "2026-11-02T04:20:54+00:00"
    assert boost_end.attributes["target_temperature"] == 22.0
    assert _state(hass, "sensor.ovenbird_decision_reason").state == "away"
    assert _state(hass, "sensor.ovenbird_room_target").state == "16.0"
    assert _state(hass, "sensor.ovenbird_room_temperature").state == "19.4"
    assert _state(hass, "button.ovenbird_pause_control").state == STATE_UNKNOWN


async def test_wood_stove_states(
    hass: HomeAssistant, loaded: FakeOvenbird, freezer: FrozenDateTimeFactory
) -> None:
    """The stove switch is on while active or while a manual start waits for its tick."""
    latest = loaded.body("GET", "decisions/latest")
    stove = load_fixture("stove_on")["stove"]
    latest["control"]["stove"] = stove
    freezer.move_to("2026-11-02T03:21:00Z")
    await _refresh(hass, freezer)
    switch = _state(hass, "switch.ovenbird_wood_stove_mode")
    assert switch.state == STATE_ON
    assert switch.attributes["request_on"] is True
    stove["request"]["until"] = "2026-11-02T03:00:00Z"
    await _refresh(hass, freezer)
    assert _state(hass, "switch.ovenbird_wood_stove_mode").state == STATE_OFF
    stove["request"]["until"] = None
    await _refresh(hass, freezer)
    assert _state(hass, "switch.ovenbird_wood_stove_mode").state == STATE_OFF
    stove["active"] = True
    stove["source"] = "auto"
    await _refresh(hass, freezer)
    switch = _state(hass, "switch.ovenbird_wood_stove_mode")
    assert switch.state == STATE_ON
    assert switch.attributes["source"] == "auto"
    stove["enabled"] = False
    await _refresh(hass, freezer)
    assert _state(hass, "switch.ovenbird_wood_stove_mode").state == STATE_UNAVAILABLE


async def test_without_control_loop(
    hass: HomeAssistant, loaded: FakeOvenbird, freezer: FrozenDateTimeFactory
) -> None:
    """A service without a control loop leaves the control entities unknown."""
    latest = loaded.body("GET", "decisions/latest")
    latest["control"] = None
    latest["decision"] = None
    health = loaded.body("GET", "health")
    health["checks"]["alarms"] = "disabled"
    health["checks"]["heishamon"] = "disabled"
    await _refresh(hass, freezer)
    for entity_id in (
        "sensor.ovenbird_control_mode",
        "sensor.ovenbird_water_setpoint",
        "sensor.ovenbird_room_temperature",
        "sensor.ovenbird_room_target",
        "sensor.ovenbird_decision_reason",
        "sensor.ovenbird_last_decision",
        "binary_sensor.ovenbird_sending_to_pump",
        "binary_sensor.ovenbird_away",
        "binary_sensor.ovenbird_heishamon",
    ):
        assert _state(hass, entity_id).state == STATE_UNKNOWN, entity_id
    assert _state(hass, "sensor.ovenbird_active_alarms").state == "0"
    assert _state(hass, "switch.ovenbird_boost").state == STATE_UNAVAILABLE
    assert _state(hass, "button.ovenbird_pause_control").state == STATE_UNAVAILABLE


async def test_unknown_values(
    hass: HomeAssistant, loaded: FakeOvenbird, freezer: FrozenDateTimeFactory
) -> None:
    """Codes this version does not know show as unknown, with the raw code kept."""
    latest = loaded.body("GET", "decisions/latest")
    latest["decision"]["reason"] = "brand_new_reason"
    latest["control"]["mode"] = "turbo"
    snapshot = loaded.body("GET", "snapshot")
    snapshot["signals"]["main/Outside_Temp"]["fresh"] = False
    snapshot["signals"]["main/Z1_Water_Target_Temp"]["value"] = "n/a"
    del snapshot["signals"]["main/Main_Outlet_Temp"]
    snapshot["derived"]["heat_delivered_w"]["value"] = 8400.0
    snapshot["derived"]["compressor_running"]["value"] = None
    notifications = loaded.body("GET", "notifications/status")
    notifications["health"]["state"] = "brand_new"
    loaded.body("GET", "system/about")["started_at"] = None
    await _refresh(hass, freezer)
    reason = _state(hass, "sensor.ovenbird_decision_reason")
    assert reason.state == STATE_UNKNOWN
    assert reason.attributes["code"] == "brand_new_reason"
    assert _state(hass, "sensor.ovenbird_control_mode").state == STATE_UNKNOWN
    assert _state(hass, "sensor.ovenbird_outside_temperature").state == STATE_UNKNOWN
    assert _state(hass, "sensor.ovenbird_pump_water_target").state == STATE_UNKNOWN
    assert _state(hass, "sensor.ovenbird_outlet_temperature").state == STATE_UNKNOWN
    assert _state(hass, "sensor.ovenbird_heat_delivered").state == "8400.0"
    assert _state(hass, "binary_sensor.ovenbird_compressor").state == STATE_UNKNOWN
    assert _state(hass, "sensor.ovenbird_notification_status").state == STATE_UNKNOWN
    assert _state(hass, "sensor.ovenbird_started").state == STATE_UNKNOWN


async def test_notifications_failing(
    hass: HomeAssistant, loaded: FakeOvenbird, freezer: FrozenDateTimeFactory
) -> None:
    """A failing channel turns the notification problem on."""
    loaded.body("GET", "notifications/status")["health"] = {
        "state": "failing",
        "reason": "ntfy failed",
        "failing_channels": ["ntfy"],
        "pending": ["low_flow"],
    }
    await _refresh(hass, freezer)
    problem = _state(hass, "binary_sensor.ovenbird_notifications")
    assert problem.state == STATE_ON
    assert problem.attributes["failing_channels"] == ["ntfy"]
    assert problem.attributes["pending"] == ["low_flow"]
    assert _state(hass, "sensor.ovenbird_notification_status").state == "failing"


async def test_without_notifier(
    hass: HomeAssistant, loaded: FakeOvenbird, freezer: FrozenDateTimeFactory
) -> None:
    """Without a notifier the problem is unknown and the test button unavailable."""
    loaded.set(
        "GET",
        "notifications/status",
        {"configured": False, "ntfy": {"configured": False}, "deadman": {"configured": False}},
    )
    await _refresh(hass, freezer)
    assert _state(hass, "binary_sensor.ovenbird_notifications").state == STATE_UNKNOWN
    assert _state(hass, "button.ovenbird_send_test_notification").state == STATE_UNAVAILABLE


async def test_watchdog_attributes_before_first_read(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    fake_api: FakeOvenbird,
) -> None:
    """Before the first good read the other entities are unavailable, not stale."""
    fake_api.fail_all(TimeoutError())
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert _state(hass, "binary_sensor.ovenbird_connection").state == STATE_OFF
    assert _state(hass, "binary_sensor.ovenbird_alarm").state == STATE_UNAVAILABLE
    assert _state(hass, "switch.ovenbird_boost").state == STATE_UNAVAILABLE
    assert _state(hass, "button.ovenbird_pause_control").state == STATE_UNAVAILABLE
