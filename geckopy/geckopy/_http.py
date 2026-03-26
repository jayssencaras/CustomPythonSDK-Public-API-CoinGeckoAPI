"""Internal HTTP transport with retries, rate limiting, and typed errors."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Mapping, Optional

import httpx

from .exceptions import (
    GeckoConnectionError,
    GeckoError,
    GeckoServerError,
    NotFoundError,
    RateLimitError,
)
from .rate_limiter import TokenBucketRateLimiter


@dataclass(frozen=True, slots=True)
class RequestSpec:
    """Request parameters for the transport layer."""

    method: str
    endpoint: str
    params: Mapping[str, str | int | float]
    headers: Mapping[str, str]


def _get_request_id(headers: httpx.Headers) -> Optional[str]:
    """Best-effort extraction of an upstream request id."""
    for key in ("x-request-id", "request-id", "x_cg_request_id"):
        value = headers.get(key)
        if value:
            return str(value)
    return None


def _parse_retry_after(headers: httpx.Headers) -> Optional[int]:
    """Parse `Retry-After` header into an integer seconds value."""
    raw = headers.get("retry-after") or headers.get("Retry-After")
    if raw is None:
        return None
    try:
        # Can be "W" seconds or an HTTP date; keep it simple.
        seconds = int(float(raw))
        return max(0, seconds)
    except (TypeError, ValueError):
        return None


def _backoff_seconds(attempt: int) -> float:
    """Exponential backoff (1, 2, 4, ...) with a small jitter."""
    base = 2**attempt
    jitter = (attempt % 3) * 0.1
    return float(base + jitter)


class SyncTransport:
    """Sync HTTP transport used by :class:`~geckopy.client.GeckoClient`."""

    def __init__(
        self,
        *,
        client: httpx.Client,
        rate_limiter: TokenBucketRateLimiter,
        retries: int,
        api_key: Optional[str],
        api_key_header: str,
    ) -> None:
        self._client = client
        self._rate_limiter = rate_limiter
        self._retries = retries
        self._api_key = api_key
        self._api_key_header = api_key_header

    def request(self, *, spec: RequestSpec) -> httpx.Response:
        """Execute a single HTTP request with retry + error mapping."""
        api_headers: dict[str, str] = dict(spec.headers)
        if self._api_key:
            api_headers[self._api_key_header] = self._api_key

        last_exc: Optional[Exception] = None
        for attempt in range(self._retries + 1):
            self._rate_limiter.acquire_sync()
            try:
                response = self._client.request(
                    spec.method,
                    spec.endpoint,
                    params=spec.params,
                    headers=api_headers,
                )
            except httpx.RequestError as exc:  # includes timeouts and DNS errors
                last_exc = exc
                if attempt >= self._retries:
                    raise GeckoConnectionError(
                        message=str(exc), request_id=None, status_code=None
                    ) from exc
                time.sleep(_backoff_seconds(attempt))
                continue

            status_code = response.status_code
            if status_code == 200:
                return response

            request_id = _get_request_id(response.headers)
            if status_code == 429:
                retry_after = _parse_retry_after(response.headers)
                if attempt < self._retries:
                    sleep_s = float(retry_after or _backoff_seconds(attempt))
                    time.sleep(max(0.0, sleep_s))
                    continue
                raise RateLimitError(
                    message="Rate limit exceeded",
                    request_id=request_id,
                    status_code=status_code,
                    retry_after=retry_after,
                )
            if status_code == 404:
                raise NotFoundError(
                    message="Resource not found",
                    request_id=request_id,
                    status_code=status_code,
                )
            if 500 <= status_code <= 599:
                if attempt < self._retries:
                    time.sleep(_backoff_seconds(attempt))
                    continue
                raise GeckoServerError(
                    message="CoinGecko server error",
                    request_id=request_id,
                    status_code=status_code,
                )

            # Fallback for other client errors.
            if attempt < self._retries and 400 <= status_code <= 499:
                # Usually don't retry other 4xx; keep only if retries explicitly set.
                time.sleep(_backoff_seconds(attempt))
                continue

            message = f"Unexpected HTTP status code: {status_code}"
            raise GeckoError(message=message, request_id=request_id, status_code=status_code)

        # Should be unreachable because we either return or raise.
        assert last_exc is not None  # pragma: no cover
        raise GeckoConnectionError(message=str(last_exc), request_id=None, status_code=None)


class AsyncTransport:
    """Async HTTP transport used by :class:`~geckopy.async_client.AsyncGeckoClient`."""

    def __init__(
        self,
        *,
        client: httpx.AsyncClient,
        rate_limiter: TokenBucketRateLimiter,
        retries: int,
        api_key: Optional[str],
        api_key_header: str,
    ) -> None:
        self._client = client
        self._rate_limiter = rate_limiter
        self._retries = retries
        self._api_key = api_key
        self._api_key_header = api_key_header

    async def request(self, *, spec: RequestSpec) -> httpx.Response:
        """Execute a single HTTP request with retry + error mapping."""
        api_headers: dict[str, str] = dict(spec.headers)
        if self._api_key:
            api_headers[self._api_key_header] = self._api_key

        last_exc: Optional[Exception] = None
        for attempt in range(self._retries + 1):
            await self._rate_limiter.acquire_async()
            try:
                response = await self._client.request(
                    spec.method,
                    spec.endpoint,
                    params=spec.params,
                    headers=api_headers,
                )
            except httpx.RequestError as exc:
                last_exc = exc
                if attempt >= self._retries:
                    raise GeckoConnectionError(
                        message=str(exc), request_id=None, status_code=None
                    ) from exc
                await asyncio.sleep(_backoff_seconds(attempt))
                continue

            status_code = response.status_code
            if status_code == 200:
                return response

            request_id = _get_request_id(response.headers)
            if status_code == 429:
                retry_after = _parse_retry_after(response.headers)
                if attempt < self._retries:
                    sleep_s = float(retry_after or _backoff_seconds(attempt))
                    await asyncio.sleep(max(0.0, sleep_s))
                    continue
                raise RateLimitError(
                    message="Rate limit exceeded",
                    request_id=request_id,
                    status_code=status_code,
                    retry_after=retry_after,
                )
            if status_code == 404:
                raise NotFoundError(
                    message="Resource not found",
                    request_id=request_id,
                    status_code=status_code,
                )
            if 500 <= status_code <= 599:
                if attempt < self._retries:
                    await asyncio.sleep(_backoff_seconds(attempt))
                    continue
                raise GeckoServerError(
                    message="CoinGecko server error",
                    request_id=request_id,
                    status_code=status_code,
                )

            if attempt < self._retries and 400 <= status_code <= 499:
                await asyncio.sleep(_backoff_seconds(attempt))
                continue

            message = f"Unexpected HTTP status code: {status_code}"
            raise GeckoError(message=message, request_id=request_id, status_code=status_code)

        assert last_exc is not None  # pragma: no cover
        raise GeckoConnectionError(message=str(last_exc), request_id=None, status_code=None)


__all__ = ["AsyncTransport", "RequestSpec", "SyncTransport"]

