"""Serve the bundled dashboard card and load it in every dashboard."""

from __future__ import annotations

from pathlib import Path
from typing import Final

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration
from homeassistant.util.hass_dict import HassKey

from .const import CARD_FILENAME, DOMAIN, FRONTEND_URL_BASE

FRONTEND_DIR: Final = Path(__file__).parent / "frontend"
DATA_FRONTEND: HassKey[str] = HassKey(f"{DOMAIN}_frontend")


def card_url(version: str) -> str:
    """Return the module URL of the card with a cache-busting version."""
    return f"{FRONTEND_URL_BASE}/{CARD_FILENAME}?v={version}"


async def async_register_frontend(hass: HomeAssistant) -> str:
    """Serve the frontend folder once and register the card as an extra module.

    Returns
    -------
    str
        The registered module URL.
    """
    if (registered := hass.data.get(DATA_FRONTEND)) is not None:
        return registered
    integration = await async_get_integration(hass, DOMAIN)
    await hass.http.async_register_static_paths(
        [StaticPathConfig(FRONTEND_URL_BASE, str(FRONTEND_DIR), cache_headers=True)]
    )
    url = card_url(str(integration.version))
    add_extra_js_url(hass, url)
    hass.data[DATA_FRONTEND] = url
    return url
