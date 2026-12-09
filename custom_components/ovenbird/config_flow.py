"""Config flow of the ovenbird integration."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, override

import probatio
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_API_TOKEN, CONF_URL, CONF_VERIFY_SSL
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import (
    OvenbirdAuthError,
    OvenbirdClient,
    OvenbirdConnectionError,
    OvenbirdError,
    OvenbirdForbiddenError,
    OvenbirdLockedOutError,
    OvenbirdResponseError,
    OvenbirdTlsError,
    normalize_url,
)
from .const import (
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL_S,
    DOMAIN,
    LOGGER,
    MAX_SCAN_INTERVAL_S,
    MIN_SCAN_INTERVAL_S,
    SUPPORTED_API_VERSIONS,
)

URL_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.URL))
TOKEN_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
DEFAULT_TITLE = "ovenbird"
FORM_PLACEHOLDERS = {
    "example_url": "http://ovenbird.local:8080",
    "supported": "",
    "api_version": "",
}


class UnsupportedApiVersionError(Exception):
    """ovenbird speaks an API version this integration does not know.

    Parameters
    ----------
    api_version
        The version ovenbird reported.
    """

    def __init__(self, api_version: object) -> None:
        """Store the reported version."""
        super().__init__(str(api_version))
        self.api_version = api_version


def connection_schema(defaults: Mapping[str, Any]) -> probatio.Schema:
    """Return the form asking for the URL, the token and the certificate check."""
    return probatio.Schema(
        {
            probatio.Required(CONF_URL, default=defaults.get(CONF_URL, "")): URL_SELECTOR,
            probatio.Required(CONF_API_TOKEN): TOKEN_SELECTOR,
            probatio.Required(CONF_VERIFY_SSL, default=defaults.get(CONF_VERIFY_SSL, True)): bool,
        }
    )


TOKEN_SCHEMA = probatio.Schema({probatio.Required(CONF_API_TOKEN): TOKEN_SELECTOR})


async def validate_connection(hass: HomeAssistant, url: str, token: str, verify_ssl: bool) -> str:
    """Check that ovenbird answers, speaks a known API and accepts the operate token.

    Parameters
    ----------
    hass
        Home Assistant.
    url
        Normalised base URL.
    token
        The operate token.
    verify_ssl
        Whether to check the TLS certificate.

    Returns
    -------
    str
        The ovenbird version.

    Raises
    ------
    OvenbirdError
        When a call fails.
    UnsupportedApiVersionError
        When the API version is not supported.
    """
    client = OvenbirdClient(async_get_clientsession(hass, verify_ssl=verify_ssl), url, token)
    about = await client.about()
    api_version = about.get("api_version")
    if api_version not in SUPPORTED_API_VERSIONS:
        raise UnsupportedApiVersionError(api_version)
    await client.check_operate()
    version = about.get("version")
    return version if isinstance(version, str) else ""


def error_key(err: Exception) -> str:
    """Return the form error key of a failed validation."""
    if isinstance(err, UnsupportedApiVersionError):
        return "unsupported_api_version"
    if isinstance(err, OvenbirdTlsError):
        return "tls_error"
    if isinstance(err, OvenbirdConnectionError):
        return "cannot_connect"
    if isinstance(err, OvenbirdAuthError):
        return "invalid_auth"
    if isinstance(err, OvenbirdLockedOutError):
        return "locked_out"
    if isinstance(err, OvenbirdForbiddenError):
        return "write_refused"
    if isinstance(err, OvenbirdResponseError):
        return "not_ovenbird"
    return "unknown"


class OvenbirdConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up ovenbird from its URL and the operate token."""

    VERSION = 1
    MINOR_VERSION = 1

    async def _async_validate(
        self, url: str, token: str, verify_ssl: bool
    ) -> tuple[dict[str, str], dict[str, str]]:
        """Validate the input and return the form errors and placeholders.

        Parameters
        ----------
        url
            Normalised base URL.
        token
            The operate token.
        verify_ssl
            Whether to check the TLS certificate.
        """
        try:
            await validate_connection(self.hass, url, token, verify_ssl)
        except UnsupportedApiVersionError as err:
            supported = ", ".join(str(version) for version in sorted(SUPPORTED_API_VERSIONS))
            return (
                {"base": error_key(err)},
                {"api_version": str(err.api_version), "supported": supported},
            )
        except OvenbirdError as err:
            return {"base": error_key(err)}, {}
        except Exception:
            LOGGER.exception("Unexpected error while checking ovenbird")
            return {"base": "unknown"}, {}
        return {}, {}

    @staticmethod
    def _normalize(raw: str) -> str | None:
        """Return the normalised URL, ``None`` when it is not a usable URL."""
        try:
            return normalize_url(raw)
        except ValueError:
            return None

    @override
    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for the URL and the operate token."""
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {**FORM_PLACEHOLDERS}
        if user_input is not None:
            url = self._normalize(user_input[CONF_URL])
            if url is None:
                errors[CONF_URL] = "invalid_url"
            else:
                await self.async_set_unique_id(url)
                self._abort_if_unique_id_configured()
                errors, found = await self._async_validate(
                    url, user_input[CONF_API_TOKEN], user_input[CONF_VERIFY_SSL]
                )
                placeholders.update(found)
                if not errors:
                    return self.async_create_entry(
                        title=DEFAULT_TITLE,
                        data={
                            CONF_URL: url,
                            CONF_API_TOKEN: user_input[CONF_API_TOKEN],
                            CONF_VERIFY_SSL: user_input[CONF_VERIFY_SSL],
                        },
                    )
        return self.async_show_form(
            step_id="user",
            data_schema=connection_schema(user_input or {}),
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        """Start the reauthentication after ovenbird refused the token."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a new operate token."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {
            "url": entry.data[CONF_URL],
            "supported": "",
            "api_version": "",
        }
        if user_input is not None:
            errors, found = await self._async_validate(
                entry.data[CONF_URL],
                user_input[CONF_API_TOKEN],
                entry.data.get(CONF_VERIFY_SSL, True),
            )
            placeholders.update(found)
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_API_TOKEN: user_input[CONF_API_TOKEN]}
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=TOKEN_SCHEMA,
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the URL, the token or the certificate check."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {**FORM_PLACEHOLDERS}
        if user_input is not None:
            url = self._normalize(user_input[CONF_URL])
            if url is None:
                errors[CONF_URL] = "invalid_url"
            elif url != entry.unique_id and self._url_in_use(url):
                return self.async_abort(reason="already_configured")
            else:
                errors, found = await self._async_validate(
                    url, user_input[CONF_API_TOKEN], user_input[CONF_VERIFY_SSL]
                )
                placeholders.update(found)
                if not errors:
                    return self.async_update_reload_and_abort(
                        entry,
                        unique_id=url,
                        data_updates={
                            CONF_URL: url,
                            CONF_API_TOKEN: user_input[CONF_API_TOKEN],
                            CONF_VERIFY_SSL: user_input[CONF_VERIFY_SSL],
                        },
                    )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=connection_schema(user_input or dict(entry.data)),
            errors=errors,
            description_placeholders=placeholders,
        )

    def _url_in_use(self, url: str) -> bool:
        """Whether another entry already uses ``url``."""
        return any(
            entry.unique_id == url
            for entry in self.hass.config_entries.async_entries(DOMAIN, include_ignore=True)
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OvenbirdOptionsFlow:
        """Return the options flow."""
        return OvenbirdOptionsFlow()


class OvenbirdOptionsFlow(OptionsFlowWithReload):
    """Change how often ovenbird is read."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for the poll interval."""
        if user_input is not None:
            return self.async_create_entry(
                data={CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL])}
            )
        current = self.config_entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_S)
        schema = probatio.Schema(
            {
                probatio.Required(CONF_SCAN_INTERVAL, default=current): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_SCAN_INTERVAL_S,
                        max=MAX_SCAN_INTERVAL_S,
                        step=5,
                        unit_of_measurement="s",
                        mode=NumberSelectorMode.BOX,
                    )
                )
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
