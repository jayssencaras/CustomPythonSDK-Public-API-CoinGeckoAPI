"""Asynchronous CoinGecko client."""

from __future__ import annotations

from typing import Optional

import httpx

from ._http import AsyncTransport
from .endpoints.coins import AsyncCoinsEndpoint, AsyncSimplePriceEndpoint
from .endpoints.markets import AsyncMarketsEndpoint
from .endpoints.ping import AsyncPingEndpoint
from .rate_limiter import TokenBucketRateLimiter


class AsyncGeckoClient:
    """Main asynchronous entry point for geckopy.

    Args:
        api_key: Optional CoinGecko Pro API key (sent via header).
        base_url: Upstream API base URL.
        timeout: Timeout in seconds for each request.
        retries: Number of retries to attempt on transient failures.
        rate_limit_calls_per_minute: Token bucket rate limit.
    """

    def __init__(
        self,
        *,
        api_key: Optional[str] = None,
        base_url: str = "https://api.coingecko.com/api/v3",
        timeout: float = 10.0,
        retries: int = 2,
        rate_limit_calls_per_minute: int = 60,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._retries = retries
        burst_size = min(10, max(1, rate_limit_calls_per_minute))
        self._rate_limiter = TokenBucketRateLimiter(calls_per_minute=rate_limit_calls_per_minute, burst_size=burst_size)

        self._http_client = httpx.AsyncClient(base_url=self._base_url, timeout=self._timeout)
        self._transport = AsyncTransport(
            client=self._http_client,
            rate_limiter=self._rate_limiter,
            retries=self._retries,
            api_key=self._api_key,
            api_key_header="x-cg-pro-api-key",
        )

        self._coins: Optional[AsyncCoinsEndpoint] = None
        self._markets: Optional[AsyncMarketsEndpoint] = None
        self._simple: Optional[AsyncSimplePriceEndpoint] = None
        self._ping: Optional[AsyncPingEndpoint] = None

    async def __aenter__(self) -> "AsyncGeckoClient":
        """Enter async context manager and return the client."""
        return self

    async def __aexit__(self, exc_type: object, exc: object, tb: object) -> None:
        """Exit async context manager and close underlying HTTP resources."""
        await self.close()

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._http_client.aclose()

    @property
    def coins(self) -> AsyncCoinsEndpoint:
        """Access the `/coins` endpoint group."""
        if self._coins is None:
            self._coins = AsyncCoinsEndpoint(self._transport)
        return self._coins

    @property
    def markets(self) -> AsyncMarketsEndpoint:
        """Access the `/coins/markets` endpoint."""
        if self._markets is None:
            self._markets = AsyncMarketsEndpoint(self._transport)
        return self._markets

    @property
    def simple(self) -> AsyncSimplePriceEndpoint:
        """Access the `/simple` endpoints (currently price)."""
        if self._simple is None:
            self._simple = AsyncSimplePriceEndpoint(self._transport)
        return self._simple

    @property
    def ping(self) -> AsyncPingEndpoint:
        """Access the `/ping` endpoint."""
        if self._ping is None:
            self._ping = AsyncPingEndpoint(self._transport)
        return self._ping


__all__ = ["AsyncGeckoClient"]

