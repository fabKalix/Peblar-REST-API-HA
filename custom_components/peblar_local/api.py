"""Minimal async client for the Peblar local REST API."""

from __future__ import annotations

import asyncio
from typing import Any

import aiohttp

API_PATH = "/api/wlac/v1"
REQUEST_TIMEOUT = 10
RATE_LIMIT_RETRIES = 2


class PeblarError(Exception):
    """Base error."""


class PeblarConnectionError(PeblarError):
    """Cannot reach the charger."""


class PeblarAuthError(PeblarError):
    """Token missing or invalid (HTTP 401)."""


class PeblarForbiddenError(PeblarError):
    """Request not allowed, e.g. API is in ReadOnly mode (HTTP 403)."""


class PeblarRateLimitError(PeblarError):
    """Rate limit exceeded (HTTP 429)."""


class PeblarApi:
    """Client for http://<host>/api/wlac/v1."""

    def __init__(self, session: aiohttp.ClientSession, host: str, token: str) -> None:
        self._session = session
        self._token = token
        self._base = f"http://{host}{API_PATH}"

    async def _request(
        self,
        method: str,
        endpoint: str,
        *,
        json: dict[str, Any] | None = None,
        auth: bool = True,
    ) -> Any:
        headers = {"Authorization": self._token} if auth else {}
        url = f"{self._base}/{endpoint}"

        for attempt in range(RATE_LIMIT_RETRIES + 1):
            try:
                async with asyncio.timeout(REQUEST_TIMEOUT):
                    async with self._session.request(
                        method, url, headers=headers, json=json
                    ) as resp:
                        status = resp.status
                        if status == 429:
                            if attempt < RATE_LIMIT_RETRIES:
                                await asyncio.sleep(1 + attempt)
                                continue
                            raise PeblarRateLimitError("Rate limit exceeded")
                        if status == 401:
                            raise PeblarAuthError("Invalid API token")
                        if status == 403:
                            raise PeblarForbiddenError(
                                "Request forbidden (is the API in ReadWrite mode?)"
                            )
                        if status >= 400:
                            detail = ""
                            try:
                                detail = (await resp.json(content_type=None)).get(
                                    "statusmsg", ""
                                )
                            except (aiohttp.ClientError, ValueError, AttributeError):
                                pass
                            raise PeblarError(f"HTTP {status}: {detail}")
                        if status == 204:
                            return None
                        try:
                            return await resp.json(content_type=None)
                        except ValueError:
                            return None
            except (TimeoutError, aiohttp.ClientError) as err:
                raise PeblarConnectionError(
                    f"Error communicating with charger: {err}"
                ) from err
        raise PeblarRateLimitError("Rate limit exceeded")  # pragma: no cover

    async def get_health(self) -> dict[str, Any]:
        """Return ApiVersion/AccessMode. No token required."""
        return await self._request("GET", "health", auth=False)

    async def get_system(self) -> dict[str, Any]:
        return await self._request("GET", "system")

    async def get_ev_interface(self) -> dict[str, Any]:
        return await self._request("GET", "evinterface")

    async def get_meter(self) -> dict[str, Any]:
        return await self._request("GET", "meter")

    async def patch_ev_interface(self, **fields: Any) -> None:
        """Update ChargeCurrentLimit (mA) and/or Force1Phase."""
        await self._request("PATCH", "evinterface", json=fields)

    async def authorize_charge_session(
        self, *, token: str | None = None, name: str | None = None
    ) -> None:
        """(De)authorize a session using an RFID token from the local list."""
        body: dict[str, Any] = {"Method": "Rfid"}
        if token:
            body["Token"] = token
        elif name:
            body["Name"] = name
        else:
            raise ValueError("token or name is required")
        await self._request("POST", "authorization/charge-session", json=body)
