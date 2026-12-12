"""Small asynchronous client for the ovenbird HTTP API v1."""

from __future__ import annotations

import json
from datetime import datetime
from http import HTTPStatus
from typing import Any, Final
from urllib.parse import urlsplit, urlunsplit

import aiohttp

from .const import REQUEST_TIMEOUT_S

type JsonObject = dict[str, Any]

API_PREFIX: Final = "api/v1"
REQUEST_MARKER: Final = {"X-Ovenbird-Request": "1"}
DEFAULT_PORTS: Final = {"http": 80, "https": 443}
TEST_RATE_CODE: Final = "test_rate"


class OvenbirdError(Exception):
    """Base error of the ovenbird client.

    Parameters
    ----------
    detail
        Human readable reason, as ovenbird or the transport reported it.
    status
        HTTP status of the answer, ``None`` when there was none.
    """

    def __init__(self, detail: str = "", status: int | None = None) -> None:
        """Store the reason and the HTTP status."""
        super().__init__(detail or self.__class__.__name__)
        self.detail = detail
        self.status = status


class OvenbirdConnectionError(OvenbirdError):
    """ovenbird could not be reached or did not answer in time."""


class OvenbirdTlsError(OvenbirdConnectionError):
    """The TLS handshake failed, for example on an untrusted certificate."""


class OvenbirdResponseError(OvenbirdError):
    """ovenbird answered with something that is not a valid API response."""


class OvenbirdAuthError(OvenbirdError):
    """The token was refused (``401``)."""


class OvenbirdForbiddenError(OvenbirdError):
    """The request was refused for its role or the request rules (``403``)."""


class OvenbirdBadRequestError(OvenbirdError):
    """The request body or a value was refused (``400``, ``422``)."""


class OvenbirdConflictError(OvenbirdError):
    """The request does not fit the current state of ovenbird (``409``)."""


class OvenbirdRetryLaterError(OvenbirdError):
    """Base of the ``429`` answers that carry a wait time.

    Parameters
    ----------
    detail
        Reason given by ovenbird.
    status
        HTTP status of the answer.
    retry_after
        Seconds to wait before the next attempt, ``None`` when not given.
    """

    def __init__(
        self, detail: str = "", status: int | None = None, retry_after: float | None = None
    ) -> None:
        """Store the reason, the status and the wait time."""
        super().__init__(detail, status)
        self.retry_after = retry_after


class OvenbirdLockedOutError(OvenbirdRetryLaterError):
    """Too many failed logins from this address: ovenbird refuses for a while."""


class OvenbirdTestRateError(OvenbirdRetryLaterError):
    """Test notifications are limited and the limit is reached."""


def normalize_url(raw: str) -> str:
    """Return the canonical form of an ovenbird base URL.

    Parameters
    ----------
    raw
        URL as the user typed it.

    Returns
    -------
    str
        Lower case scheme and host, no default port, no query, fragment or trailing slash.

    Raises
    ------
    ValueError
        When the text is not an ``http`` or ``https`` URL with a host.
    """
    parts = urlsplit(raw.strip())
    scheme = parts.scheme.lower()
    if scheme not in DEFAULT_PORTS or not parts.hostname:
        raise ValueError("not an http(s) URL with a host")
    if parts.username or parts.password:
        raise ValueError("credentials in the URL are not supported")
    host = parts.hostname.lower()
    if ":" in host:
        host = f"[{host}]"
    port = parts.port
    netloc = host if port in (None, DEFAULT_PORTS[scheme]) else f"{host}:{port}"
    path = parts.path.rstrip("/")
    return urlunsplit((scheme, netloc, path, "", ""))


def iso_time(moment: datetime) -> str:
    """Format an aware time as the ISO 8601 text the API expects."""
    return moment.isoformat()


def _detail_of(body: Any, fallback: str) -> str:
    """Return the human readable reason from an error body.

    Parameters
    ----------
    body
        Decoded JSON body, or ``None``.
    fallback
        Text to return when the body carries no reason.
    """
    detail = body.get("detail") if isinstance(body, dict) else None
    if isinstance(detail, str):
        return detail
    if isinstance(detail, dict) and isinstance(detail.get("message"), str):
        return str(detail["message"])
    if isinstance(detail, list) and detail:
        first = detail[0]
        if isinstance(first, dict) and isinstance(first.get("msg"), str):
            return str(first["msg"])
    return fallback


def _retry_after(response: aiohttp.ClientResponse, body: Any) -> float | None:
    """Return the wait time of a ``429`` from its header or body."""
    header = response.headers.get("Retry-After")
    if header is not None:
        try:
            return float(header)
        except ValueError:
            pass
    detail = body.get("detail") if isinstance(body, dict) else None
    if isinstance(detail, dict) and isinstance(detail.get("retry_after_s"), int | float):
        return float(detail["retry_after_s"])
    return None


def _is_test_rate(body: Any) -> bool:
    """Whether a ``429`` body is the test notification limit."""
    detail = body.get("detail") if isinstance(body, dict) else None
    return isinstance(detail, dict) and detail.get("code") == TEST_RATE_CODE


class OvenbirdClient:
    """Client for the ovenbird HTTP API, authenticated with the operate token.

    Parameters
    ----------
    session
        Shared aiohttp session.
    base_url
        Normalised base URL of ovenbird (see :func:`normalize_url`).
    token
        The operate token, sent as ``Authorization: Bearer``.
    """

    def __init__(self, session: aiohttp.ClientSession, base_url: str, token: str) -> None:
        """Store the session, the base URL and the token."""
        self._session = session
        self.base_url = base_url
        self._token = token

    def _url(self, path: str) -> str:
        """Return the full URL of an API path."""
        return f"{self.base_url}/{API_PREFIX}/{path}"

    async def _request(self, method: str, path: str, body: JsonObject | None = None) -> JsonObject:
        """Send one request and return the decoded JSON object.

        Parameters
        ----------
        method
            HTTP method.
        path
            Path below ``api/v1/``.
        body
            JSON body of a state-changing request; ``GET`` sends none.

        Raises
        ------
        OvenbirdError
            A subclass that matches the failure.
        """
        headers = {"Authorization": f"Bearer {self._token}", "Accept": "application/json"}
        if method != "GET":
            headers.update(REQUEST_MARKER)
        try:
            async with self._session.request(
                method,
                self._url(path),
                headers=headers,
                json=None if method == "GET" else (body or {}),
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT_S),
                allow_redirects=False,
            ) as response:
                text = await response.text()
                return self._decode(response, text)
        except aiohttp.ClientSSLError as err:
            raise OvenbirdTlsError(str(err)) from err
        except (aiohttp.ClientError, TimeoutError) as err:
            raise OvenbirdConnectionError(str(err) or err.__class__.__name__) from err

    @staticmethod
    def _decode(response: aiohttp.ClientResponse, text: str) -> JsonObject:
        """Turn an answer into a JSON object or the matching error.

        Parameters
        ----------
        response
            The answer.
        text
            Its body as text.

        Raises
        ------
        OvenbirdError
            A subclass that matches the status or a malformed body.
        """
        try:
            body: Any = json.loads(text) if text else None
        except ValueError:
            body = None
        status = response.status
        if HTTPStatus.OK <= status < HTTPStatus.MULTIPLE_CHOICES:
            if not isinstance(body, dict):
                raise OvenbirdResponseError("the answer is not a JSON object", status)
            return body
        detail = _detail_of(body, f"HTTP {status}")
        if status == HTTPStatus.UNAUTHORIZED:
            raise OvenbirdAuthError(detail, status)
        if status == HTTPStatus.FORBIDDEN:
            raise OvenbirdForbiddenError(detail, status)
        if status == HTTPStatus.TOO_MANY_REQUESTS:
            wait = _retry_after(response, body)
            if _is_test_rate(body):
                raise OvenbirdTestRateError(detail, status, wait)
            raise OvenbirdLockedOutError(detail, status, wait)
        if status in (HTTPStatus.BAD_REQUEST, HTTPStatus.UNPROCESSABLE_ENTITY):
            raise OvenbirdBadRequestError(detail, status)
        if status == HTTPStatus.CONFLICT:
            raise OvenbirdConflictError(detail, status)
        raise OvenbirdResponseError(detail, status)

    async def health(self) -> JsonObject:
        """Return ``GET health``."""
        return await self._request("GET", "health")

    async def about(self) -> JsonObject:
        """Return ``GET system/about``."""
        return await self._request("GET", "system/about")

    async def latest_decision(self) -> JsonObject:
        """Return ``GET decisions/latest``: the newest decision and the control status."""
        return await self._request("GET", "decisions/latest")

    async def snapshot(self) -> JsonObject:
        """Return ``GET snapshot``: the latest value of every signal."""
        return await self._request("GET", "snapshot")

    async def notifications(self) -> JsonObject:
        """Return ``GET notifications/status``."""
        return await self._request("GET", "notifications/status")

    async def check_operate(self) -> None:
        """Prove that the token may use operate actions under the request rules.

        Sends ``POST config/validate`` with no changes, which checks the role and the
        request rules and changes nothing. A service without a configuration store
        has no such route; that ``404`` is accepted because the token was already
        checked by an authenticated read.

        Raises
        ------
        OvenbirdError
            When the call is refused for another reason.
        """
        try:
            await self._request("POST", "config/validate", {"changes": {}})
        except OvenbirdBadRequestError, OvenbirdConflictError:
            return
        except OvenbirdResponseError as err:
            if err.status != HTTPStatus.NOT_FOUND:
                raise

    async def pause(self, reason: str | None = None) -> JsonObject:
        """Pause control with ``POST control/pause``.

        Parameters
        ----------
        reason
            Optional note for the audit trail, at most 200 characters.
        """
        body: JsonObject = {} if not reason else {"reason": reason}
        return await self._request("POST", "control/pause", body)

    async def resume(self) -> JsonObject:
        """Resume control with ``POST control/resume``."""
        return await self._request("POST", "control/resume", {})

    async def start_boost(
        self,
        *,
        offset_k: float | None = None,
        target_c: float | None = None,
        duration_s: float | None = None,
        until: datetime | None = None,
    ) -> JsonObject:
        """Start a boost with ``POST control/boost``.

        Parameters
        ----------
        offset_k
            Room target shift from comfort in K.
        target_c
            Absolute room target in °C.
        duration_s
            Length of the boost in seconds.
        until
            End of the boost.
        """
        body: JsonObject = {}
        if offset_k is not None:
            body["offset_k"] = offset_k
        if target_c is not None:
            body["target_c"] = target_c
        if duration_s is not None:
            body["duration_s"] = duration_s
        if until is not None:
            body["until"] = iso_time(until)
        return await self._request("POST", "control/boost", body)

    async def end_boost(self) -> JsonObject:
        """End the boost with ``DELETE control/boost``."""
        return await self._request("DELETE", "control/boost", {})

    async def set_away(
        self,
        *,
        until: datetime,
        target_c: float | None = None,
        comfort_lead_s: float | None = None,
    ) -> JsonObject:
        """Set an away period with ``PUT control/away``.

        Parameters
        ----------
        until
            When the house should be back at comfort.
        target_c
            Room target while away in °C.
        comfort_lead_s
            Seconds before ``until`` at which heating back to comfort starts.
        """
        body: JsonObject = {"until": iso_time(until)}
        if target_c is not None:
            body["target_c"] = target_c
        if comfort_lead_s is not None:
            body["comfort_lead_s"] = comfort_lead_s
        return await self._request("PUT", "control/away", body)

    async def end_away(self) -> JsonObject:
        """End the away period with ``DELETE control/away``."""
        return await self._request("DELETE", "control/away", {})

    async def wood_stove(self, *, on: bool, until: datetime | None = None) -> JsonObject:
        """Start or stop wood-stove mode with ``POST control/stove``.

        Parameters
        ----------
        on
            Start (``True``) or stop (``False``).
        until
            End of the request; the service default when omitted.
        """
        body: JsonObject = {"on": on}
        if until is not None:
            body["until"] = iso_time(until)
        return await self._request("POST", "control/stove", body)

    async def test_notification(self) -> JsonObject:
        """Send a test message to every channel with ``POST notifications/test``."""
        return await self._request("POST", "notifications/test", {})
