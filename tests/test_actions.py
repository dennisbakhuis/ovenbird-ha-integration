"""Tests of the switches, buttons and integration actions, with their error mapping."""

from __future__ import annotations

from typing import Any

import aiohttp
import pytest
from homeassistant.components.button import DOMAIN as BUTTON_DOMAIN
from homeassistant.components.button import SERVICE_PRESS
from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN
from homeassistant.config_entries import SOURCE_REAUTH
from homeassistant.const import (
    ATTR_CONFIG_ENTRY_ID,
    ATTR_ENTITY_ID,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ovenbird.const import DOMAIN

from .conftest import ENTRY_ID, FakeOvenbird, state_of

BOOST = "switch.ovenbird_boost"
STOVE = "switch.ovenbird_wood_stove_mode"
CONTROL = "switch.ovenbird_control"
TEST = "button.ovenbird_send_test_notification"


async def _action(hass: HomeAssistant, name: str, data: dict[str, Any] | None = None) -> None:
    """Call an ovenbird action and wait for it."""
    await hass.services.async_call(DOMAIN, name, data or {}, blocking=True)


async def test_boost_switch(
    hass: HomeAssistant, setup_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> None:
    """The boost switch starts a default boost and ends it, then refreshes."""
    reads = len(fake_api.calls("GET", "health"))
    await hass.services.async_call(
        SWITCH_DOMAIN, SERVICE_TURN_ON, {ATTR_ENTITY_ID: BOOST}, blocking=True
    )
    await hass.async_block_till_done()
    assert fake_api.calls("POST", "control/boost")[-1][0] == {}
    assert len(fake_api.calls("GET", "health")) > reads
    await hass.services.async_call(
        SWITCH_DOMAIN, SERVICE_TURN_OFF, {ATTR_ENTITY_ID: BOOST}, blocking=True
    )
    assert fake_api.calls("DELETE", "control/boost")[-1][0] == {}


async def test_stove_switch(
    hass: HomeAssistant, setup_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> None:
    """The wood stove switch asks for a manual start and a stop."""
    await hass.services.async_call(
        SWITCH_DOMAIN, SERVICE_TURN_ON, {ATTR_ENTITY_ID: STOVE}, blocking=True
    )
    await hass.services.async_call(
        SWITCH_DOMAIN, SERVICE_TURN_OFF, {ATTR_ENTITY_ID: STOVE}, blocking=True
    )
    bodies = [data for data, _headers in fake_api.calls("POST", "control/stove")]
    assert bodies == [{"on": True}, {"on": False}]


async def test_control_switch_pauses_and_resumes(
    hass: HomeAssistant, setup_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> None:
    """Turning the control switch off pauses and turning it on resumes, without a reason."""
    await hass.services.async_call(
        SWITCH_DOMAIN, SERVICE_TURN_OFF, {ATTR_ENTITY_ID: CONTROL}, blocking=True
    )
    data, headers = fake_api.calls("POST", "control/pause")[-1]
    assert data == {}
    assert headers["X-Ovenbird-Request"] == "1"
    await hass.services.async_call(
        SWITCH_DOMAIN, SERVICE_TURN_ON, {ATTR_ENTITY_ID: CONTROL}, blocking=True
    )
    data, headers = fake_api.calls("POST", "control/resume")[-1]
    assert data == {}
    assert headers["X-Ovenbird-Request"] == "1"


async def test_test_button(
    hass: HomeAssistant, setup_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> None:
    """The test button sends a test notification."""
    await hass.services.async_call(BUTTON_DOMAIN, SERVICE_PRESS, {ATTR_ENTITY_ID: TEST}, True)
    assert len(fake_api.calls("POST", "notifications/test")) == 1


async def test_test_notification_not_delivered(
    hass: HomeAssistant, setup_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> None:
    """A test that a channel did not accept is reported as an error."""
    fake_api.body("POST", "notifications/test")["test"] = {
        "ok": False,
        "error": "Telegram: OSError: timed out",
    }
    with pytest.raises(HomeAssistantError) as caught:
        await _action(hass, "send_test_notification")
    assert caught.value.translation_key == "test_failed"
    assert caught.value.translation_placeholders == {"error": "Telegram: OSError: timed out"}


async def test_pause_action(
    hass: HomeAssistant, setup_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> None:
    """The pause action passes the reason; the config entry may be named."""
    await _action(hass, "pause", {ATTR_CONFIG_ENTRY_ID: ENTRY_ID, "reason": "maintenance"})
    assert fake_api.calls("POST", "control/pause")[-1][0] == {"reason": "maintenance"}


async def test_pause_reason_too_long(hass: HomeAssistant, setup_entry: MockConfigEntry) -> None:
    """A reason over 200 characters is refused before anything is sent."""
    with pytest.raises(Exception, match="length"):
        await _action(hass, "pause", {"reason": "x" * 201})


async def test_resume_action(
    hass: HomeAssistant, setup_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> None:
    """The resume action posts an empty body; the config entry may be named."""
    await _action(hass, "resume", {ATTR_CONFIG_ENTRY_ID: ENTRY_ID})
    assert fake_api.calls("POST", "control/resume")[-1][0] == {}


@pytest.mark.parametrize(
    ("data", "body"),
    [
        ({}, {}),
        ({"offset": -1.5, "duration": {"hours": 3}}, {"offset_k": -1.5, "duration_s": 10800.0}),
        (
            {"target_temperature": 22, "until": "2026-12-24T18:00:00+00:00"},
            {"target_c": 22.0, "until": "2026-12-24T18:00:00+00:00"},
        ),
    ],
)
async def test_start_boost_action(
    hass: HomeAssistant,
    setup_entry: MockConfigEntry,
    fake_api: FakeOvenbird,
    data: dict[str, Any],
    body: dict[str, Any],
) -> None:
    """The boost action turns its fields into the API body."""
    await _action(hass, "start_boost", data)
    assert fake_api.calls("POST", "control/boost")[-1][0] == body


async def test_start_boost_local_time(
    hass: HomeAssistant, setup_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> None:
    """A time without a zone is read in the Home Assistant time zone."""
    await hass.config.async_set_time_zone("Europe/Berlin")
    await _action(hass, "start_boost", {"until": "2026-12-24 18:00:00"})
    assert fake_api.calls("POST", "control/boost")[-1][0] == {"until": "2026-12-24T17:00:00+00:00"}


@pytest.mark.parametrize(
    ("data", "first", "second"),
    [
        ({"offset": 1, "target_temperature": 22}, "offset", "target_temperature"),
        ({"duration": {"hours": 1}, "until": "2026-12-24 18:00:00"}, "duration", "until"),
    ],
)
async def test_start_boost_exclusive_fields(
    hass: HomeAssistant,
    setup_entry: MockConfigEntry,
    fake_api: FakeOvenbird,
    data: dict[str, Any],
    first: str,
    second: str,
) -> None:
    """Fields that exclude each other are refused with a translated message."""
    with pytest.raises(ServiceValidationError) as caught:
        await _action(hass, "start_boost", data)
    assert caught.value.translation_key == "exclusive_fields"
    assert caught.value.translation_placeholders == {"first": first, "second": second}
    assert not fake_api.calls("POST", "control/boost")


async def test_end_boost_action(
    hass: HomeAssistant, setup_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> None:
    """The end boost action sends the delete."""
    await _action(hass, "end_boost")
    assert len(fake_api.calls("DELETE", "control/boost")) == 1


async def test_set_away_action(
    hass: HomeAssistant, setup_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> None:
    """The away action sends the return time, the target and the lead."""
    await _action(
        hass,
        "set_away",
        {
            "until": "2026-12-27T18:00:00+00:00",
            "target_temperature": 15,
            "comfort_lead": {"hours": 4},
        },
    )
    assert fake_api.calls("PUT", "control/away")[-1][0] == {
        "until": "2026-12-27T18:00:00+00:00",
        "target_c": 15.0,
        "comfort_lead_s": 14400.0,
    }
    await _action(hass, "set_away", {"until": "2026-12-27T18:00:00+00:00"})
    assert fake_api.calls("PUT", "control/away")[-1][0] == {"until": "2026-12-27T18:00:00+00:00"}


async def test_end_away_action(
    hass: HomeAssistant, setup_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> None:
    """The end away action sends the delete."""
    await _action(hass, "end_away")
    assert len(fake_api.calls("DELETE", "control/away")) == 1


async def test_wood_stove_action(
    hass: HomeAssistant, setup_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> None:
    """The wood stove action sends on or off with an optional end."""
    await _action(hass, "set_wood_stove", {"active": True, "until": "2026-12-24T23:00:00Z"})
    await _action(hass, "set_wood_stove", {"active": False})
    bodies = [data for data, _headers in fake_api.calls("POST", "control/stove")]
    assert bodies == [{"on": True, "until": "2026-12-24T23:00:00+00:00"}, {"on": False}]


async def test_test_notification_action(
    hass: HomeAssistant, setup_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> None:
    """The test notification action sends the test."""
    await _action(hass, "send_test_notification")
    assert len(fake_api.calls("POST", "notifications/test")) == 1


@pytest.mark.parametrize(
    ("method", "path", "call", "route", "error", "key", "placeholders"),
    [
        (
            "POST",
            "control/boost",
            ("start_boost", {}),
            {"status": 400, "body": {"detail": "the room target must lie -3 to +2 K"}},
            ServiceValidationError,
            "invalid_request",
            {"detail": "the room target must lie -3 to +2 K"},
        ),
        (
            "POST",
            "control/boost",
            ("start_boost", {}),
            {"status": 409, "body": {"detail": "away is set; end it before a boost"}},
            HomeAssistantError,
            "conflict",
            {"detail": "away is set; end it before a boost"},
        ),
        (
            "POST",
            "control/pause",
            ("pause", {}),
            {"status": 409, "body": {"detail": "control mode is shadow", "mode": {}}},
            HomeAssistantError,
            "conflict",
            {"detail": "control mode is shadow"},
        ),
        (
            "POST",
            "control/resume",
            ("resume", {}),
            {"status": 403, "body": {"detail": "this action needs the operate role"}},
            HomeAssistantError,
            "forbidden",
            {"detail": "this action needs the operate role"},
        ),
        (
            "PUT",
            "control/away",
            ("set_away", {"until": "2026-12-27T18:00:00Z"}),
            {"status": 403, "body": {"detail": "this action needs the operate role"}},
            HomeAssistantError,
            "forbidden",
            {"detail": "this action needs the operate role"},
        ),
        (
            "POST",
            "notifications/test",
            ("send_test_notification", {}),
            {
                "status": 429,
                "body": {"detail": {"code": "test_rate", "message": "x", "retry_after_s": 12.2}},
            },
            HomeAssistantError,
            "test_rate",
            {"seconds": "13"},
        ),
        (
            "POST",
            "notifications/test",
            ("send_test_notification", {}),
            {"status": 429, "body": {"detail": {"code": "test_rate", "message": "x"}}},
            HomeAssistantError,
            "test_rate",
            {"seconds": "?"},
        ),
        (
            "DELETE",
            "control/away",
            ("end_away", {}),
            {"status": 429, "body": {"detail": "too many failed logins"}},
            HomeAssistantError,
            "locked_out",
            None,
        ),
        (
            "DELETE",
            "control/boost",
            ("end_boost", {}),
            {"exc": aiohttp.ClientConnectionError("refused")},
            HomeAssistantError,
            "cannot_connect",
            {"error": "refused"},
        ),
        (
            "POST",
            "control/stove",
            ("set_wood_stove", {"active": True}),
            {"status": 500, "body": {"detail": "boom"}},
            HomeAssistantError,
            "api_error",
            {"error": "boom"},
        ),
    ],
)
async def test_error_mapping(
    hass: HomeAssistant,
    setup_entry: MockConfigEntry,
    fake_api: FakeOvenbird,
    method: str,
    path: str,
    call: tuple[str, dict[str, Any]],
    route: dict[str, Any],
    error: type[HomeAssistantError],
    key: str,
    placeholders: dict[str, str] | None,
) -> None:
    """Each API refusal becomes a translated Home Assistant error."""
    fake_api.set(method, path, **route)
    with pytest.raises(error) as caught:
        await _action(hass, *call)
    assert type(caught.value) is error
    assert caught.value.translation_domain == DOMAIN
    assert caught.value.translation_key == key
    assert caught.value.translation_placeholders == placeholders


async def test_auth_error_starts_reauth(
    hass: HomeAssistant, setup_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> None:
    """A refused token on an action raises and starts the reauthentication."""
    fake_api.set("POST", "control/pause", {"detail": "authentication required"}, status=401)
    with pytest.raises(HomeAssistantError) as caught:
        await hass.services.async_call(
            SWITCH_DOMAIN, SERVICE_TURN_OFF, {ATTR_ENTITY_ID: CONTROL}, blocking=True
        )
    assert caught.value.translation_key == "auth_failed"
    await hass.async_block_till_done()
    flows = hass.config_entries.flow.async_progress()
    assert [flow["context"]["source"] for flow in flows] == [SOURCE_REAUTH]


async def test_action_with_unknown_entry(hass: HomeAssistant, setup_entry: MockConfigEntry) -> None:
    """An action for an entry that does not exist is refused."""
    with pytest.raises(ServiceValidationError):
        await _action(hass, "end_boost", {ATTR_CONFIG_ENTRY_ID: "nope"})


async def test_action_without_entry(hass: HomeAssistant, setup_entry: MockConfigEntry) -> None:
    """An action after the only entry was unloaded is refused."""
    await hass.config_entries.async_unload(setup_entry.entry_id)
    with pytest.raises(ServiceValidationError):
        await _action(hass, "end_boost")


async def test_control_switch_state_and_attributes(
    hass: HomeAssistant, config_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> None:
    """The control switch is on while automatic and not paused, with its attributes."""
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    state = state_of(hass, CONTROL)
    assert state.state == "on"
    assert state.attributes["effective_mode"] == "auto"
    assert state.attributes["reset_pending"] is False
    assert state.attributes["command_hold"] is None


async def test_control_switch_off_when_paused(
    hass: HomeAssistant, config_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> None:
    """A paused installation shows the control switch off with the effective mode."""
    control = fake_api.body("GET", "decisions/latest")["control"]
    control["paused"] = True
    control["mode"] = "shadow"
    control["adapter"]["hold"] = "safety"
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    state = state_of(hass, CONTROL)
    assert state.state == "off"
    assert state.attributes["effective_mode"] == "shadow"
    assert state.attributes["command_hold"] == "safety"


async def test_control_unavailable_without_auto(
    hass: HomeAssistant, config_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> None:
    """The control switch is unavailable when ovenbird is not configured for auto."""
    fake_api.body("GET", "decisions/latest")["control"]["configured_mode"] = "shadow"
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert state_of(hass, CONTROL).state == "unavailable"
