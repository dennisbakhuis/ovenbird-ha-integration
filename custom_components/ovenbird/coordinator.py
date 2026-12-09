"""Polling coordinator of the ovenbird integration."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import override

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    JsonObject,
    OvenbirdAuthError,
    OvenbirdClient,
    OvenbirdConnectionError,
    OvenbirdError,
    OvenbirdLockedOutError,
)
from .const import (
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL_S,
    DOMAIN,
    ISSUE_UNREACHABLE,
    ISSUE_UNSUPPORTED_API,
    LOGGER,
    SLOW_REFRESH,
    SUPPORTED_API_VERSIONS,
    UNREACHABLE_ISSUE_AFTER,
)
from .models import OvenbirdData

type OvenbirdConfigEntry = ConfigEntry[OvenbirdCoordinator]


class OvenbirdCoordinator(DataUpdateCoordinator[OvenbirdData]):
    """Reads the state of one ovenbird service.

    Every cycle reads ``health``, ``decisions/latest`` and ``snapshot`` one after the
    other; ``notifications/status`` and ``system/about`` follow every few minutes.

    Parameters
    ----------
    hass
        Home Assistant.
    entry
        The config entry of this ovenbird.
    client
        API client for it.
    """

    config_entry: OvenbirdConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: OvenbirdConfigEntry, client: OvenbirdClient
    ) -> None:
        """Set up the coordinator with the poll interval from the options."""
        interval = int(entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_S))
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=interval),
        )
        self.client = client
        self.unreachable_since: datetime | None = None
        self.last_problem: str | None = None
        self._slow_at: datetime | None = None
        self._notifications: JsonObject | None = None
        self._about: JsonObject | None = None

    async def async_initial_refresh(self) -> None:
        """Run the first refresh without failing the setup when ovenbird is down.

        A watchdog must exist while ovenbird is unreachable, so only a refused token
        or an unsupported API version stop the setup.

        Raises
        ------
        ConfigEntryAuthFailed
            When ovenbird refuses the token.
        ConfigEntryError
            When ovenbird speaks an API version this integration does not support.
        """
        await self._async_refresh(
            log_failures=True, raise_on_auth_failed=True, raise_on_entry_error=True
        )

    @override
    async def _async_update_data(self) -> OvenbirdData:
        """Read ovenbird and return the combined state.

        Raises
        ------
        UpdateFailed
            When ovenbird cannot be reached or answers with an error.
        ConfigEntryAuthFailed
            When ovenbird refuses the token.
        ConfigEntryError
            When the API version is not supported.
        """
        try:
            data = await self._read()
        except OvenbirdAuthError as err:
            self.last_problem = "auth_failed"
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN, translation_key="auth_failed"
            ) from err
        except OvenbirdLockedOutError as err:
            self.last_problem = "locked_out"
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="locked_out",
                retry_after=err.retry_after,
            ) from err
        except OvenbirdConnectionError as err:
            self.last_problem = "cannot_connect"
            self._note_unreachable()
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="cannot_connect",
                translation_placeholders={"error": err.detail},
            ) from err
        except OvenbirdError as err:
            self.last_problem = "api_error"
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="api_error",
                translation_placeholders={"error": err.detail},
            ) from err
        self._note_reachable()
        self.last_problem = None
        self._sync_device_version(data.version)
        return data

    def _sync_device_version(self, version: str | None) -> None:
        """Keep the software version of the ovenbird device up to date."""
        registry = dr.async_get(self.hass)
        device = registry.async_get_device_by_identifier(
            (DOMAIN, self.config_entry.entry_id), self.config_entry.entry_id
        )
        if device is not None and version is not None and device.sw_version != version:
            registry.async_update_device(device.id, sw_version=version)

    async def _read(self) -> OvenbirdData:
        """Call the endpoints of one cycle in turn.

        Raises
        ------
        OvenbirdError
            On the first call that fails.
        ConfigEntryError
            When the API version is not supported.
        """
        health = await self.client.health()
        self._check_api_version(health.get("api_version"))
        latest = await self.client.latest_decision()
        snapshot = await self.client.snapshot()
        now = dt_util.utcnow()
        if self._slow_at is None or now - self._slow_at >= SLOW_REFRESH:
            self._notifications = await self.client.notifications()
            self._about = await self.client.about()
            self._slow_at = now
        return OvenbirdData(
            health=health,
            latest=latest,
            snapshot=snapshot,
            notifications=self._notifications,
            about=self._about,
        )

    def _check_api_version(self, api_version: object) -> None:
        """Raise and open a repair issue when the API version is not supported.

        Raises
        ------
        ConfigEntryError
            When ``api_version`` is not one of the supported versions.
        """
        if api_version in SUPPORTED_API_VERSIONS:
            ir.async_delete_issue(self.hass, DOMAIN, self._issue_id(ISSUE_UNSUPPORTED_API))
            return
        self.last_problem = "unsupported_api_version"
        placeholders = {
            "title": self.config_entry.title,
            "api_version": str(api_version),
            "supported": ", ".join(str(version) for version in sorted(SUPPORTED_API_VERSIONS)),
        }
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            self._issue_id(ISSUE_UNSUPPORTED_API),
            is_fixable=False,
            severity=ir.IssueSeverity.ERROR,
            translation_key=ISSUE_UNSUPPORTED_API,
            translation_placeholders=placeholders,
        )
        raise ConfigEntryError(
            translation_domain=DOMAIN,
            translation_key="unsupported_api_version",
            translation_placeholders=placeholders,
        )

    def _issue_id(self, kind: str) -> str:
        """Return the repair issue id of ``kind`` for this entry."""
        return f"{kind}_{self.config_entry.entry_id}"

    def _note_unreachable(self) -> None:
        """Remember when ovenbird became unreachable and raise an issue after a while."""
        now = dt_util.utcnow()
        if self.unreachable_since is None:
            self.unreachable_since = now
        if now - self.unreachable_since < UNREACHABLE_ISSUE_AFTER:
            return
        minutes = int(UNREACHABLE_ISSUE_AFTER.total_seconds() // 60)
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            self._issue_id(ISSUE_UNREACHABLE),
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=ISSUE_UNREACHABLE,
            translation_placeholders={
                "title": self.config_entry.title,
                "url": self.client.base_url,
                "minutes": str(minutes),
            },
        )

    def _note_reachable(self) -> None:
        """Forget the outage and close its repair issue."""
        self.unreachable_since = None
        ir.async_delete_issue(self.hass, DOMAIN, self._issue_id(ISSUE_UNREACHABLE))

    @property
    def reachable(self) -> bool:
        """Whether the last refresh read ovenbird."""
        return self.last_update_success and self.data is not None
