"""Synchronous CoinGecko client."""

from __future__ import annotations

from typing import Optional

import httpx

from ._http import SyncTransport
from .endpoints.coins import CoinsEndpoint, SimplePriceEndpoint
from .endpoints.markets import MarketsEndpoint
from .endpoints.ping import PingEndpoint
from .rate_limiter import TokenBucketRateLimiter


class GeckoClient:
    """Main synchronous entry point for geckopy.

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

        self._http_client = httpx.Client(base_url=self._base_url, timeout=self._timeout)
        self._transport = SyncTransport(
            client=self._http_client,
            rate_limiter=self._rate_limiter,
            retries=self._retries,
            api_key=self._api_key,
            api_key_header="x-cg-pro-api-key",
        )

        self._coins: Optional[CoinsEndpoint] = None
        self._markets: Optional[MarketsEndpoint] = None
        self._simple: Optional[SimplePriceEndpoint] = None
        self._ping: Optional[PingEndpoint] = None

    def __enter__(self) -> "GeckoClient":
        """Enter context manager and return the client."""

        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        """Exit context manager and close underlying HTTP resources."""

        self.close()

    def close(self) -> None:
        """Close the underlying HTTP client."""

        self._http_client.close()

    @property
    def coins(self) -> CoinsEndpoint:
        """Access the `/coins` endpoint group."""

        if self._coins is None:
            self._coins = CoinsEndpoint(self._transport)
        return self._coins

    @property
    def markets(self) -> MarketsEndpoint:
        """Access the `/coins/markets` endpoint."""

        if self._markets is None:
            self._markets = MarketsEndpoint(self._transport)
        return self._markets

    @property
    def simple(self) -> SimplePriceEndpoint:
        """Access the `/simple` endpoints (currently price)."""

        if self._simple is None:
            self._simple = SimplePriceEndpoint(self._transport)
        return self._simple

    @property
    def ping(self) -> PingEndpoint:
        """Access the `/ping` endpoint."""

        if self._ping is None:
            self._ping = PingEndpoint(self._transport)
        return self._ping


__all__ = ["GeckoClient"]

