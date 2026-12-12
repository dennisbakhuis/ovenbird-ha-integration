"""Tests of the ovenbird API client: URLs, headers, bodies and error mapping."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any
from unittest.mock import MagicMock

import aiohttp
import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from custom_components.ovenbird.api import (
    OvenbirdAuthError,
    OvenbirdBadRequestError,
    OvenbirdClient,
    OvenbirdConflictError,
    OvenbirdConnectionError,
    OvenbirdError,
    OvenbirdForbiddenError,
    OvenbirdLockedOutError,
    OvenbirdResponseError,
    OvenbirdTestRateError,
    OvenbirdTlsError,
    normalize_url,
)

from .conftest import BASE_URL, TOKEN, FakeOvenbird

UNTIL = datetime(2026, 12, 24, 18, 0, tzinfo=UTC)


@pytest.fixture
def client(hass: HomeAssistant, fake_api: FakeOvenbird) -> OvenbirdClient:
    """Return a client bound to the fake API."""
    return OvenbirdClient(async_get_clientsession(hass), BASE_URL, TOKEN)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("http://ovenbird.local:8080", "http://ovenbird.local:8080"),
        ("  HTTP://OvenBird.Local:8080/  ", "http://ovenbird.local:8080"),
        ("https://ovenbird.local:443/", "https://ovenbird.local"),
        ("http://ovenbird.local:80", "http://ovenbird.local"),
        ("https://proxy.local/ovenbird/?a=1#x", "https://proxy.local/ovenbird"),
        ("http://[::1]:8099", "http://[::1]:8099"),
    ],
)
def test_normalize_url(raw: str, expected: str) -> None:
    """Normalising keeps scheme, host, port and path in one canonical form."""
    assert normalize_url(raw) == expected


@pytest.mark.parametrize(
    "raw", ["ovenbird.local:8080", "ftp://ovenbird.local", "http://", "http://user:pw@host"]
)
def test_normalize_url_refuses(raw: str) -> None:
    """Text that is no usable http(s) URL is refused."""
    with pytest.raises(ValueError, match="URL"):
        normalize_url(raw)


async def test_get_sends_token_without_marker(
    client: OvenbirdClient, fake_api: FakeOvenbird
) -> None:
    """A read carries the bearer token and no request marker or body."""
    assert (await client.health())["api_version"] == 1
    data, headers = fake_api.calls("GET", "health")[0]
    assert data is None
    assert headers["Authorization"] == f"Bearer {TOKEN}"
    assert "X-Ovenbird-Request" not in headers


async def test_reads(client: OvenbirdClient, fake_api: FakeOvenbird) -> None:
    """Every read returns the recorded body of its route."""
    assert (await client.about())["timezone"] == "UTC"
    assert (await client.latest_decision())["decision"]["setpoint"] == 32
    assert "signals" in await client.snapshot()
    assert (await client.notifications())["configured"] is True


@pytest.mark.parametrize(
    ("method", "path", "call", "body"),
    [
        ("POST", "control/pause", lambda c: c.pause(), {}),
        ("POST", "control/pause", lambda c: c.pause("maintenance"), {"reason": "maintenance"}),
        ("POST", "control/resume", lambda c: c.resume(), {}),
        ("POST", "control/boost", lambda c: c.start_boost(), {}),
        (
            "POST",
            "control/boost",
            lambda c: c.start_boost(offset_k=1.5, duration_s=3600.0),
            {"offset_k": 1.5, "duration_s": 3600.0},
        ),
        (
            "POST",
            "control/boost",
            lambda c: c.start_boost(target_c=22.0, until=UNTIL),
            {"target_c": 22.0, "until": "2026-12-24T18:00:00+00:00"},
        ),
        ("DELETE", "control/boost", lambda c: c.end_boost(), {}),
        (
            "PUT",
            "control/away",
            lambda c: c.set_away(until=UNTIL),
            {"until": "2026-12-24T18:00:00+00:00"},
        ),
        (
            "PUT",
            "control/away",
            lambda c: c.set_away(until=UNTIL, target_c=15.0, comfort_lead_s=7200.0),
            {"until": "2026-12-24T18:00:00+00:00", "target_c": 15.0, "comfort_lead_s": 7200.0},
        ),
        ("DELETE", "control/away", lambda c: c.end_away(), {}),
        ("POST", "control/stove", lambda c: c.wood_stove(on=True), {"on": True}),
        (
            "POST",
            "control/stove",
            lambda c: c.wood_stove(on=False, until=UNTIL),
            {"on": False, "until": "2026-12-24T18:00:00+00:00"},
        ),
        ("POST", "notifications/test", lambda c: c.test_notification(), {}),
        ("POST", "config/validate", lambda c: c.check_operate(), {"changes": {}}),
    ],
)
async def test_writes_follow_request_rules(
    client: OvenbirdClient,
    fake_api: FakeOvenbird,
    method: str,
    path: str,
    call: Callable[[OvenbirdClient], Awaitable[Any]],
    body: dict[str, object],
) -> None:
    """Every write sends a JSON object with the token and the request marker."""
    await call(client)
    data, headers = fake_api.calls(method, path)[-1]
    assert data == body
    assert headers["X-Ovenbird-Request"] == "1"
    assert headers["Authorization"] == f"Bearer {TOKEN}"


@pytest.mark.parametrize(
    ("status", "body", "headers", "error", "detail"),
    [
        (401, {"detail": "authentication required"}, {}, OvenbirdAuthError, "authentication"),
        (403, {"detail": "this action needs the admin role"}, {}, OvenbirdForbiddenError, "admin"),
        (400, {"detail": "on must be true or false"}, {}, OvenbirdBadRequestError, "on must"),
        (422, {"detail": [{"msg": "field required"}]}, {}, OvenbirdBadRequestError, "field"),
        (409, {"detail": "away is set; end it before a boost"}, {}, OvenbirdConflictError, "away"),
        (500, None, {}, OvenbirdResponseError, "HTTP 500"),
        (404, {"detail": "Not Found"}, {}, OvenbirdResponseError, "Not Found"),
        (409, {"detail": {"other": 1}}, {}, OvenbirdConflictError, "HTTP 409"),
        (409, {"detail": []}, {}, OvenbirdConflictError, "HTTP 409"),
        (409, {"detail": ["text"]}, {}, OvenbirdConflictError, "HTTP 409"),
    ],
)
async def test_error_statuses(
    client: OvenbirdClient,
    fake_api: FakeOvenbird,
    status: int,
    body: dict[str, object] | None,
    headers: dict[str, str],
    error: type[OvenbirdError],
    detail: str,
) -> None:
    """Each refusal maps to its own error with the reason ovenbird gave."""
    fake_api.set("POST", "control/boost", body, status=status, headers=headers)
    with pytest.raises(error) as caught:
        await client.start_boost()
    assert detail in str(caught.value)
    assert caught.value.status == status


async def test_lockout_reads_retry_after_header(
    client: OvenbirdClient, fake_api: FakeOvenbird
) -> None:
    """A lockout carries the wait time from the Retry-After header."""
    fake_api.set(
        "GET",
        "health",
        {"detail": "too many failed logins"},
        status=429,
        headers={"Retry-After": "16"},
    )
    with pytest.raises(OvenbirdLockedOutError) as caught:
        await client.health()
    assert caught.value.retry_after == 16.0


async def test_lockout_without_wait_time(client: OvenbirdClient, fake_api: FakeOvenbird) -> None:
    """A lockout with an unreadable Retry-After has no wait time."""
    fake_api.set(
        "GET",
        "health",
        {"detail": "too many failed logins"},
        status=429,
        headers={"Retry-After": "soon"},
    )
    with pytest.raises(OvenbirdLockedOutError) as caught:
        await client.health()
    assert caught.value.retry_after is None


async def test_test_rate_reads_body(client: OvenbirdClient, fake_api: FakeOvenbird) -> None:
    """The test notification limit is told apart from a lockout and carries its wait."""
    fake_api.set(
        "POST",
        "notifications/test",
        {"detail": {"code": "test_rate", "message": "wait a bit", "retry_after_s": 12}},
        status=429,
    )
    with pytest.raises(OvenbirdTestRateError) as caught:
        await client.test_notification()
    assert caught.value.retry_after == 12.0
    assert caught.value.detail == "wait a bit"


async def test_non_json_answer(client: OvenbirdClient, fake_api: FakeOvenbird) -> None:
    """An answer that is not JSON is a response error."""
    fake_api.set("GET", "health", text="<html>proxy</html>")
    with pytest.raises(OvenbirdResponseError):
        await client.health()


async def test_json_that_is_no_object(client: OvenbirdClient, fake_api: FakeOvenbird) -> None:
    """A JSON answer that is not an object is a response error."""
    fake_api.set("GET", "health", [1, 2])
    with pytest.raises(OvenbirdResponseError):
        await client.health()


async def test_empty_error_answer(client: OvenbirdClient, fake_api: FakeOvenbird) -> None:
    """An error without a body still names its status."""
    fake_api.set("GET", "health", status=502, text="")
    with pytest.raises(OvenbirdResponseError, match="HTTP 502"):
        await client.health()


@pytest.mark.parametrize(
    "exc", [aiohttp.ClientConnectionError("refused"), TimeoutError(), aiohttp.ClientError()]
)
async def test_connection_errors(
    client: OvenbirdClient, fake_api: FakeOvenbird, exc: Exception
) -> None:
    """Transport failures and timeouts become connection errors."""
    fake_api.set("GET", "health", exc=exc)
    with pytest.raises(OvenbirdConnectionError) as caught:
        await client.health()
    assert caught.value.detail


async def test_tls_error(client: OvenbirdClient, fake_api: FakeOvenbird) -> None:
    """A TLS failure is told apart from other connection errors."""
    fake_api.set("GET", "health", exc=aiohttp.ClientSSLError(MagicMock(), OSError("bad cert")))
    with pytest.raises(OvenbirdTlsError):
        await client.health()


async def test_check_operate_accepts_missing_store(
    client: OvenbirdClient, fake_api: FakeOvenbird
) -> None:
    """A service without a configuration store (404) passes the operate check."""
    fake_api.set("POST", "config/validate", {"detail": "Not Found"}, status=404)
    await client.check_operate()


@pytest.mark.parametrize("status", [400, 409])
async def test_check_operate_accepts_refused_values(
    client: OvenbirdClient, fake_api: FakeOvenbird, status: int
) -> None:
    """A refusal of the values themselves means the role and rules passed."""
    fake_api.set("POST", "config/validate", {"detail": "changes"}, status=status)
    await client.check_operate()


async def test_check_operate_refused(client: OvenbirdClient, fake_api: FakeOvenbird) -> None:
    """A 403 on the operate check is passed on."""
    fake_api.set("POST", "config/validate", {"detail": "Origin not allowed"}, status=403)
    with pytest.raises(OvenbirdForbiddenError):
        await client.check_operate()


async def test_check_operate_server_error(client: OvenbirdClient, fake_api: FakeOvenbird) -> None:
    """A server error on the operate check is passed on."""
    fake_api.set("POST", "config/validate", None, status=500)
    with pytest.raises(OvenbirdResponseError):
        await client.check_operate()
