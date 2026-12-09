"""The ovenbird integration: watchdog, entities and actions for the heat pump controller."""

from __future__ import annotations

from homeassistant.const import CONF_API_TOKEN, CONF_URL, CONF_VERIFY_SSL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import OvenbirdClient
from .const import DOMAIN, ISSUE_UNREACHABLE, ISSUE_UNSUPPORTED_API
from .coordinator import OvenbirdConfigEntry, OvenbirdCoordinator
from .frontend import async_register_frontend
from .services import async_setup_services

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.SENSOR,
    Platform.SWITCH,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the actions and the dashboard card once."""
    async_setup_services(hass)
    await async_register_frontend(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: OvenbirdConfigEntry) -> bool:
    """Connect to one ovenbird and add its entities."""
    session = async_get_clientsession(hass, verify_ssl=entry.data.get(CONF_VERIFY_SSL, True))
    client = OvenbirdClient(session, entry.data[CONF_URL], entry.data[CONF_API_TOKEN])
    coordinator = OvenbirdCoordinator(hass, entry, client)
    await coordinator.async_initial_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: OvenbirdConfigEntry) -> bool:
    """Remove the entities of one ovenbird."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: OvenbirdConfigEntry) -> None:
    """Close the repair issues of a removed ovenbird."""
    for kind in (ISSUE_UNREACHABLE, ISSUE_UNSUPPORTED_API):
        ir.async_delete_issue(hass, DOMAIN, f"{kind}_{entry.entry_id}")
