"""Async HTTP client for HaloTV's local PhoneServer API.

The TV exposes its phone-management API at ``http://<tv-ip>:8790/<token>/``
(ports 8790-8799). Every request is prefixed with the randomly generated token
shown in the TV's QR code; parent operations additionally require the
``X-Aerial-Pin`` header. Nearly every POST returns the full state JSON, which
is used by the coordinator to immediately refresh entities.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from dataclasses import dataclass
import json
from typing import Any
from urllib.parse import urlparse, urlunparse

from .const import DEFAULT_TIMEOUT, HEADER_PIN

try:
    from aiohttp import ClientError
except ImportError:  # pragma: no cover - only for standalone unit tests
    ClientError = OSError


class HaloTvError(Exception):
    """Base error for HaloTV API failures."""


class HaloTvConnectionError(HaloTvError):
    """Cannot reach the TV."""


class HaloTvTimeoutError(HaloTvConnectionError):
    """The TV did not respond in time."""


class HaloTvAuthError(HaloTvError):
    """The URL token or parental PIN was rejected."""


class HaloTvResponseError(HaloTvError):
    """The TV returned an unexpected response."""


class HaloTvLockedError(HaloTvError):
    """The TV refused a write because kids mode or desktop lock is active."""

    def __init__(self, message: str, response: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.response = response or {}


def form_value(value: Any) -> str:
    """Encode a Python value as a PhoneServer form field."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def encode_form(data: Mapping[str, Any]) -> dict[str, str]:
    """Convert a mapping of settings into ASCII form fields."""
    return {str(key): form_value(value) for key, value in data.items()}


@dataclass(slots=True)
class HaloTvClient:
    """Thin async client around the TV's NanoHTTPD endpoints.

    ``session`` is an ``aiohttp.ClientSession`` (normally obtained from
    ``homeassistant.helpers.aiohttp_client.async_get_clientsession``). It is
    passed in so the client can also be exercised without a running Home
    Assistant instance.
    """

    session: Any
    base_url: str
    pin: str | None = None
    timeout: float = DEFAULT_TIMEOUT

    def __post_init__(self) -> None:
        self.base_url = normalize_url(self.base_url)

    @property
    def token(self) -> str:
        """Return the secret token from the QR-code URL."""
        parts = [part for part in urlparse(self.base_url).path.split("/") if part]
        return parts[0] if parts else ""

    async def get_state(self) -> dict[str, Any]:
        """Fetch the complete state document from ``/api/state``."""
        return await self.request("GET", "api/state")

    async def post(
        self,
        path: str,
        data: Mapping[str, Any] | None = None,
        *,
        pin: str | None = None,
        params: Mapping[str, Any] | None = None,
        raw: bytes | None = None,
        content_type: str | None = None,
        extra_headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """POST a form or raw body to a TV endpoint and return its JSON."""
        return await self.request(
            "POST",
            path,
            data=data,
            pin=pin,
            params=params,
            raw=raw,
            content_type=content_type,
            extra_headers=extra_headers,
            timeout=timeout,
        )

    async def request(
        self,
        method: str,
        path: str,
        *,
        data: Mapping[str, Any] | None = None,
        pin: str | None = None,
        params: Mapping[str, Any] | None = None,
        raw: bytes | None = None,
        content_type: str | None = None,
        extra_headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Send one request to the TV and translate transport errors."""
        url = f"{self.base_url}/{path.lstrip('/')}"
        headers: dict[str, str] = dict(extra_headers) if extra_headers else {}
        effective_pin = self.pin if pin is None else pin
        if effective_pin:
            headers[HEADER_PIN] = effective_pin
        if raw is not None:
            body: Any = raw
            if content_type:
                headers["Content-Type"] = content_type
        else:
            body = encode_form(data) if data is not None else None

        try:
            response = await self.session.request(
                method,
                url,
                data=body,
                params=dict(params) if params else None,
                headers=headers or None,
                timeout=timeout or self.timeout,
            )
        except asyncio.TimeoutError as err:
            raise HaloTvTimeoutError("HaloTV did not respond in time") from err
        except (ClientError, OSError) as err:
            raise HaloTvConnectionError(f"Cannot connect to HaloTV: {err}") from err

        try:
            text = await response.text()
            status = response.status
        except (OSError, asyncio.TimeoutError) as err:
            raise HaloTvConnectionError(f"Cannot read HaloTV response: {err}") from err

        if status in (401, 403):
            raise HaloTvAuthError("HaloTV rejected the parental PIN")
        if status == 404:
            raise HaloTvAuthError("HaloTV URL token is invalid or the TV is not running")
        if status >= 400:
            raise HaloTvResponseError(f"HaloTV returned HTTP {status}: {text[:200]}")

        try:
            payload = json.loads(text)
        except (ValueError, TypeError) as err:
            raise HaloTvResponseError("HaloTV returned non-JSON data") from err
        if not isinstance(payload, dict):
            raise HaloTvResponseError("HaloTV returned an unexpected JSON payload")
        return payload


def normalize_url(raw: str) -> str:
    """Validate and canonicalize a TV QR-code URL.

    The TV requires a single path segment containing the secret token, e.g.
    ``http://192.168.1.20:8790/8f3a91c2/``.
    """
    value = raw.strip()
    if "://" not in value:
        # Accept a bare "host:port/token" pasted from the TV screen.
        value = "http://" + value
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Enter a full HaloTV URL such as http://192.168.1.20:8790/<token>/")
    segments = [part for part in parsed.path.split("/") if part]
    if len(segments) != 1:
        raise ValueError("The HaloTV URL must contain the single token shown on the TV")
    if parsed.query or parsed.fragment:
        raise ValueError("Remove query parameters from the HaloTV URL")
    port = parsed.port or 80
    host = parsed.hostname
    if ":" in host:
        host = f"[{host}]"
    return urlunparse((parsed.scheme, f"{host}:{port}", f"/{segments[0]}", "", "", ""))
