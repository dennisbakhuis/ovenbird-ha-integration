"""Tests of the bundled dashboard card: served and loaded without a manual resource."""

from __future__ import annotations

from http import HTTPStatus

from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.typing import ClientSessionGenerator

from custom_components.ovenbird.const import DOMAIN
from custom_components.ovenbird.frontend import async_register_frontend

CARD_URL = "/ovenbird_frontend/ovenbird-card.js?v=0.2.0"


async def test_card_module_registered(hass: HomeAssistant, setup_entry: MockConfigEntry) -> None:
    """The card is an extra frontend module with the integration version as cache buster."""
    assert CARD_URL in hass.data[DATA_EXTRA_MODULE_URL].urls


async def test_card_served(
    hass: HomeAssistant, setup_entry: MockConfigEntry, hass_client: ClientSessionGenerator
) -> None:
    """The card file is served from the integration's frontend folder."""
    client = await hass_client()
    response = await client.get(CARD_URL)
    assert response.status == HTTPStatus.OK
    body = await response.text()
    assert 'customElements.define("ovenbird-card"' in body
    assert "window.customCards" in body


async def test_registered_once(hass: HomeAssistant) -> None:
    """Setting up twice registers the path and the module only once."""
    assert await async_setup_component(hass, DOMAIN, {})
    assert await async_register_frontend(hass) == CARD_URL
    assert [url for url in hass.data[DATA_EXTRA_MODULE_URL].urls if "ovenbird" in url] == [CARD_URL]
