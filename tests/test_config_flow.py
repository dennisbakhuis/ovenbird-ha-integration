"""Tests of the config, reauth, reconfigure and options flows."""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import aiohttp
import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_API_TOKEN, CONF_URL, CONF_VERIFY_SSL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ovenbird.api import OvenbirdConflictError
from custom_components.ovenbird.config_flow import error_key
from custom_components.ovenbird.const import CONF_SCAN_INTERVAL, DOMAIN

from .conftest import BASE_URL, TOKEN, FakeOvenbird, load_fixture

NEW_TOKEN = "fake-operate-token-1111111111111111111111"
USER_INPUT = {CONF_URL: "HTTP://Ovenbird.local:8080/", CONF_API_TOKEN: TOKEN, CONF_VERIFY_SSL: True}


async def _start(hass: HomeAssistant) -> dict[str, Any]:
    """Open the user step of a new flow."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    return dict(result)


async def test_user_flow_creates_entry(hass: HomeAssistant, fake_api: FakeOvenbird) -> None:
    """A reachable ovenbird with a valid token becomes an entry with a normalised URL."""
    flow = await _start(hass)
    with patch("custom_components.ovenbird.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(flow["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "ovenbird"
    assert result["data"] == {CONF_URL: BASE_URL, CONF_API_TOKEN: TOKEN, CONF_VERIFY_SSL: True}
    assert result["result"].unique_id == BASE_URL
    assert fake_api.calls("GET", "system/about")
    assert fake_api.calls("POST", "config/validate")


async def test_user_flow_invalid_url(hass: HomeAssistant, fake_api: FakeOvenbird) -> None:
    """An address that is no http(s) URL is refused on the URL field."""
    flow = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {**USER_INPUT, CONF_URL: "ovenbird.local"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_URL: "invalid_url"}
    assert fake_api.count() == 0


async def test_user_flow_already_configured(
    hass: HomeAssistant, fake_api: FakeOvenbird, config_entry: MockConfigEntry
) -> None:
    """The same normalised URL cannot be added twice."""
    flow = await _start(hass)
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


@pytest.mark.parametrize(
    ("method", "path", "kwargs", "error"),
    [
        ("GET", "system/about", {"exc": aiohttp.ClientConnectionError()}, "cannot_connect"),
        (
            "GET",
            "system/about",
            {"exc": aiohttp.ClientSSLError(MagicMock(), OSError("certificate verify failed"))},
            "tls_error",
        ),
        ("GET", "system/about", {"status": 401, "body": {"detail": "no"}}, "invalid_auth"),
        (
            "GET",
            "system/about",
            {"status": 429, "body": {"detail": "too many failed logins"}},
            "locked_out",
        ),
        ("GET", "system/about", {"status": 404, "body": {"detail": "Not Found"}}, "not_ovenbird"),
        ("GET", "system/about", {"text": "<html></html>"}, "not_ovenbird"),
        ("POST", "config/validate", {"status": 403, "body": {"detail": "no"}}, "write_refused"),
        ("POST", "config/validate", {"status": 401, "body": {"detail": "no"}}, "invalid_auth"),
    ],
)
async def test_user_flow_errors_then_recovers(
    hass: HomeAssistant,
    fake_api: FakeOvenbird,
    method: str,
    path: str,
    kwargs: dict[str, Any],
    error: str,
) -> None:
    """Each failure shows its own error, and the flow finishes once it is fixed."""
    original = fake_api.routes[(method, path)]
    fake_api.set(method, path, **kwargs)
    flow = await _start(hass)
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}
    fake_api.routes[(method, path)] = original
    with patch("custom_components.ovenbird.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(flow["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_user_flow_unsupported_api_version(
    hass: HomeAssistant, fake_api: FakeOvenbird
) -> None:
    """An unknown API version is refused with the versions named."""
    fake_api.body("GET", "system/about")["api_version"] = 2
    flow = await _start(hass)
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "unsupported_api_version"}
    assert result["description_placeholders"] == {
        "example_url": "http://ovenbird.local:8080",
        "api_version": "2",
        "supported": "1",
    }
    assert not fake_api.calls("POST", "config/validate")


async def test_user_flow_unexpected_error(hass: HomeAssistant, fake_api: FakeOvenbird) -> None:
    """An unexpected exception shows the unknown error."""
    flow = await _start(hass)
    with patch(
        "custom_components.ovenbird.config_flow.validate_connection",
        side_effect=RuntimeError("boom"),
    ):
        result = await hass.config_entries.flow.async_configure(flow["flow_id"], USER_INPUT)
    assert result["errors"] == {"base": "unknown"}


async def test_user_flow_without_version(hass: HomeAssistant, fake_api: FakeOvenbird) -> None:
    """An answer without a version string still creates the entry."""
    fake_api.body("GET", "system/about")["version"] = None
    flow = await _start(hass)
    with patch("custom_components.ovenbird.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(flow["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_reauth_flow(
    hass: HomeAssistant, fake_api: FakeOvenbird, config_entry: MockConfigEntry
) -> None:
    """A new token is checked and stored, after a wrong one is refused."""
    result = await config_entry.start_reauth_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reauth_confirm"
    placeholders = result["description_placeholders"]
    assert placeholders is not None
    assert placeholders["url"] == BASE_URL
    fake_api.set("GET", "system/about", {"detail": "no"}, status=401)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_API_TOKEN: "wrong-token"}
    )
    assert result["errors"] == {"base": "invalid_auth"}
    fake_api.set("GET", "system/about", load_fixture("about"))
    with patch("custom_components.ovenbird.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_API_TOKEN: NEW_TOKEN}
        )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert config_entry.data[CONF_API_TOKEN] == NEW_TOKEN
    assert fake_api.calls("GET", "system/about")[-1][1]["Authorization"] == f"Bearer {NEW_TOKEN}"


async def test_reconfigure_same_url(
    hass: HomeAssistant, fake_api: FakeOvenbird, config_entry: MockConfigEntry
) -> None:
    """Reconfigure can change the token and the certificate check."""
    result = await config_entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"
    with patch("custom_components.ovenbird.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_URL: BASE_URL, CONF_API_TOKEN: NEW_TOKEN, CONF_VERIFY_SSL: False},
        )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert config_entry.data[CONF_API_TOKEN] == NEW_TOKEN
    assert config_entry.data[CONF_VERIFY_SSL] is False


async def test_reconfigure_new_url(
    hass: HomeAssistant, config_entry: MockConfigEntry, aioclient_mock: Any
) -> None:
    """Moving ovenbird to another address updates the URL and the unique id."""
    new_url = "https://heat.example.test/ovenbird"
    FakeOvenbird(aioclient_mock, new_url)
    result = await config_entry.start_reconfigure_flow(hass)
    with patch("custom_components.ovenbird.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_URL: f"{new_url}/", CONF_API_TOKEN: TOKEN, CONF_VERIFY_SSL: True},
        )
    assert result["reason"] == "reconfigure_successful"
    assert config_entry.data[CONF_URL] == new_url
    assert config_entry.unique_id == new_url


async def test_reconfigure_url_in_use(
    hass: HomeAssistant, fake_api: FakeOvenbird, config_entry: MockConfigEntry
) -> None:
    """Reconfigure refuses the URL of another entry."""
    other = MockConfigEntry(domain=DOMAIN, unique_id="http://other.local:8080", data={})
    other.add_to_hass(hass)
    result = await config_entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_URL: "http://other.local:8080", CONF_API_TOKEN: TOKEN, CONF_VERIFY_SSL: True},
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reconfigure_errors(
    hass: HomeAssistant, fake_api: FakeOvenbird, config_entry: MockConfigEntry
) -> None:
    """Reconfigure shows the URL and connection errors on its form."""
    result = await config_entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: "nope", CONF_API_TOKEN: TOKEN, CONF_VERIFY_SSL: True}
    )
    assert result["errors"] == {CONF_URL: "invalid_url"}
    fake_api.set("GET", "system/about", exc=aiohttp.ClientConnectionError())
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: BASE_URL, CONF_API_TOKEN: TOKEN, CONF_VERIFY_SSL: True}
    )
    assert result["errors"] == {"base": "cannot_connect"}


async def test_options_flow(hass: HomeAssistant, setup_entry: MockConfigEntry) -> None:
    """The poll interval is stored as a whole number of seconds and reloads the entry."""
    result = await hass.config_entries.options.async_init(setup_entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_SCAN_INTERVAL: 60.0}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert setup_entry.options == {CONF_SCAN_INTERVAL: 60}
    coordinator = setup_entry.runtime_data
    assert coordinator.update_interval is not None
    assert coordinator.update_interval.total_seconds() == 60


def test_error_key_fallback() -> None:
    """An ovenbird error without its own form error maps to unknown."""
    assert error_key(OvenbirdConflictError("busy", 409)) == "unknown"
