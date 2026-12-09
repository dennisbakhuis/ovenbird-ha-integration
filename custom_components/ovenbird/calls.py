"""Run write calls against ovenbird and turn their errors into Home Assistant errors."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from math import ceil

from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from .api import (
    JsonObject,
    OvenbirdAuthError,
    OvenbirdBadRequestError,
    OvenbirdConflictError,
    OvenbirdConnectionError,
    OvenbirdError,
    OvenbirdForbiddenError,
    OvenbirdLockedOutError,
    OvenbirdTestRateError,
)
from .const import DOMAIN
from .coordinator import OvenbirdCoordinator


def _error(key: str, **placeholders: str) -> HomeAssistantError:
    """Build a translated Home Assistant error."""
    return HomeAssistantError(
        translation_domain=DOMAIN,
        translation_key=key,
        translation_placeholders=placeholders or None,
    )


def _seconds(value: float | None) -> str:
    """Format a wait time in whole seconds, ``?`` when unknown."""
    return "?" if value is None else str(ceil(value))


def translate_error(coordinator: OvenbirdCoordinator, err: OvenbirdError) -> HomeAssistantError:
    """Return the Home Assistant error that matches an ovenbird error.

    A refused token also starts the reauthentication flow.

    Parameters
    ----------
    coordinator
        Coordinator of the config entry the call was made for.
    err
        The error of the call.
    """
    if isinstance(err, OvenbirdBadRequestError):
        return ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="invalid_request",
            translation_placeholders={"detail": err.detail},
        )
    if isinstance(err, OvenbirdConflictError):
        return _error("conflict", detail=err.detail)
    if isinstance(err, OvenbirdForbiddenError):
        return _error("forbidden", detail=err.detail)
    if isinstance(err, OvenbirdAuthError):
        coordinator.config_entry.async_start_reauth(coordinator.hass)
        return _error("auth_failed")
    if isinstance(err, OvenbirdTestRateError):
        return _error("test_rate", seconds=_seconds(err.retry_after))
    if isinstance(err, OvenbirdLockedOutError):
        return _error("locked_out")
    if isinstance(err, OvenbirdConnectionError):
        return _error("cannot_connect", error=err.detail)
    return _error("api_error", error=err.detail)


async def async_call(
    coordinator: OvenbirdCoordinator, call: Callable[[], Awaitable[JsonObject]]
) -> JsonObject:
    """Run one write call, refresh the state on success and translate failures.

    Parameters
    ----------
    coordinator
        Coordinator of the config entry the call is made for.
    call
        Starts the API call.

    Returns
    -------
    JsonObject
        The answer of ovenbird.

    Raises
    ------
    HomeAssistantError
        A translated error when ovenbird refused the call or could not be reached.
    """
    try:
        result = await call()
    except OvenbirdError as err:
        raise translate_error(coordinator, err) from err
    await coordinator.async_request_refresh()
    return result
