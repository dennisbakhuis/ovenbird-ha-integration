"""Shared fixtures: a fake ovenbird API built from recorded responses, and a set up entry."""

from __future__ import annotations

import copy
import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from unittest.mock import PropertyMock, patch

import pytest
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL, UrlManager
from homeassistant.const import CONF_API_TOKEN, CONF_URL, CONF_VERIFY_SSL
from homeassistant.core import HomeAssistant, State
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
    AiohttpClientMockResponse,
)
from yarl import URL

from custom_components.ovenbird.const import DOMAIN

FIXTURES = Path(__file__).parent / "fixtures"
BASE_URL = "http://ovenbird.local:8080"
TOKEN = "fake-operate-token-0000000000000000000000"
ENTRY_ID = "01OVENBIRDTESTENTRY000000"
VERSION = "0.6.2"

DEFAULT_ROUTES: dict[tuple[str, str], str | None] = {
    ("GET", "health"): "health",
    ("GET", "system/about"): "about",
    ("GET", "decisions/latest"): "decisions_latest",
    ("GET", "snapshot"): "snapshot",
    ("GET", "notifications/status"): "notifications",
    ("POST", "config/validate"): "config_validate",
    ("POST", "control/pause"): "pause",
    ("POST", "control/resume"): "resume",
    ("POST", "control/boost"): "boost_post",
    ("DELETE", "control/boost"): "boost_delete",
    ("PUT", "control/away"): "away_put",
    ("DELETE", "control/away"): "away_delete",
    ("POST", "control/stove"): "stove_on",
    ("POST", "notifications/test"): "notifications_test",
}


def state_of(hass: HomeAssistant, entity_id: str) -> State:
    """Return the state of an entity, failing the test when it does not exist."""
    state = hass.states.get(entity_id)
    assert state is not None, entity_id
    return state


def load_fixture(name: str) -> dict[str, Any]:
    """Return a fresh copy of a recorded ovenbird response.

    Parameters
    ----------
    name
        File name without ``.json`` in ``tests/fixtures``.
    """
    body: dict[str, Any] = json.loads((FIXTURES / f"{name}.json").read_text())
    if name in ("health", "about"):
        body["version"] = VERSION
    return copy.deepcopy(body)


@dataclass
class Route:
    """The answer the fake gives on one method and path.

    Parameters
    ----------
    status
        HTTP status.
    body
        JSON body, ``None`` for none.
    headers
        Extra response headers.
    exc
        Exception raised instead of answering.
    text
        Raw body text, used instead of ``body`` when set.
    """

    status: int = 200
    body: dict[str, Any] | list[Any] | None = None
    headers: dict[str, str] = field(default_factory=dict)
    exc: BaseException | None = None
    text: str | None = None


class FakeOvenbird:
    """Fake ovenbird API on top of the aiohttp mocker of Home Assistant.

    Parameters
    ----------
    mocker
        The aiohttp client mocker.
    base_url
        Base URL the fake answers on.
    """

    def __init__(self, mocker: AiohttpClientMocker, base_url: str = BASE_URL) -> None:
        """Register every known route with its recorded default answer."""
        self.mocker = mocker
        self.base_url = base_url
        self.routes: dict[tuple[str, str], Route] = {}
        for (method, path), fixture in DEFAULT_ROUTES.items():
            body = load_fixture(fixture) if fixture else None
            self.routes[(method, path)] = Route(body=body)
            mocker.request(method.lower(), f"{base_url}/api/v1/{path}", side_effect=self._answer)

    def set(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | list[Any] | None = None,
        *,
        status: int = 200,
        headers: dict[str, str] | None = None,
        exc: BaseException | None = None,
        text: str | None = None,
    ) -> None:
        """Change the answer of one route.

        Parameters
        ----------
        method
            HTTP method.
        path
            Path below ``api/v1/``.
        body
            JSON body.
        status
            HTTP status.
        headers
            Extra response headers.
        exc
            Exception to raise instead.
        text
            Raw body text.
        """
        self.routes[(method, path)] = Route(status, body, headers or {}, exc, text)

    def body(self, method: str, path: str) -> Any:
        """Return the current JSON body of a route, for in-place changes."""
        return self.routes[(method, path)].body

    def fail_all(self, exc: BaseException) -> None:
        """Make every route raise ``exc``."""
        for route in self.routes.values():
            route.exc = exc

    def restore(self) -> None:
        """Make every route answer again."""
        for route in self.routes.values():
            route.exc = None

    def calls(self, method: str, path: str) -> list[tuple[Any, dict[str, str]]]:
        """Return the bodies and headers sent to one route."""
        url = URL(f"{self.base_url}/api/v1/{path}")
        return [
            (data, dict(headers or {}))
            for call_method, call_url, data, headers in self.mocker.mock_calls
            if call_method.upper() == method and call_url == url
        ]

    def count(self) -> int:
        """Return the number of requests made so far."""
        return len(self.mocker.mock_calls)

    async def _answer(self, method: str, url: URL, data: Any) -> AiohttpClientMockResponse:
        """Answer one request from the route table."""
        path = url.path.split("/api/v1/", 1)[1]
        route = self.routes[(method.upper(), path)]
        if route.exc is not None:
            raise route.exc
        text = route.text if route.text is not None else json.dumps(route.body)
        return AiohttpClientMockResponse(
            method,
            url,
            status=route.status,
            text=text,
            headers={"Content-Type": "application/json", **route.headers},
        )


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Let Home Assistant load the integration from ``custom_components``."""
    return


@pytest.fixture(autouse=True)
async def frontend_ready(hass: HomeAssistant) -> None:
    """Set up ``http`` and stand in for ``frontend``, which needs its Python package."""
    await async_setup_component(hass, "http", {})
    hass.data[DATA_EXTRA_MODULE_URL] = UrlManager(lambda _change, _url: None, [])
    hass.config.components.add("frontend")


@pytest.fixture
def fake_api(aioclient_mock: AiohttpClientMocker) -> FakeOvenbird:
    """Return the fake ovenbird API."""
    return FakeOvenbird(aioclient_mock)


@pytest.fixture
def config_entry(hass: HomeAssistant) -> MockConfigEntry:
    """Return a config entry for the fake ovenbird, added to Home Assistant."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="ovenbird",
        unique_id=BASE_URL,
        entry_id=ENTRY_ID,
        data={CONF_URL: BASE_URL, CONF_API_TOKEN: TOKEN, CONF_VERIFY_SSL: True},
    )
    entry.add_to_hass(hass)
    return entry


@pytest.fixture
async def setup_entry(
    hass: HomeAssistant, config_entry: MockConfigEntry, fake_api: FakeOvenbird
) -> MockConfigEntry:
    """Set up the integration with its default entities."""
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return config_entry


@pytest.fixture
def all_entities_enabled() -> Iterator[None]:
    """Create the entities that are disabled by default as enabled."""
    with patch(
        "homeassistant.helpers.entity.Entity.entity_registry_enabled_default",
        new_callable=PropertyMock,
        return_value=True,
    ):
        yield
