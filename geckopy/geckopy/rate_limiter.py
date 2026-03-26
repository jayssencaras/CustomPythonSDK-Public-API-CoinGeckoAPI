"""Token-bucket rate limiter used to throttle outbound requests.

The CoinGecko API includes rate limiting. This SDK provides a configurable
token-bucket limiter and applies it before each request.
"""

from __future__ import annotations

import asyncio
import threading
import time
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RateLimitConfig:
    """Rate limiter configuration."""

    calls_per_minute: int
    burst_size: int


class TokenBucketRateLimiter:
    """Token bucket rate limiter.

    This limiter allows up to ``burst_size`` bursts and replenishes tokens at a
    steady rate derived from ``calls_per_minute``.
    """

    def __init__(self, *, calls_per_minute: int, burst_size: int) -> None:
        if calls_per_minute <= 0:
            raise ValueError("calls_per_minute must be > 0")
        if burst_size <= 0:
            raise ValueError("burst_size must be > 0")

        self._cfg = RateLimitConfig(calls_per_minute=calls_per_minute, burst_size=burst_size)
        self._tokens: float = float(burst_size)
        self._last_refill: float = time.monotonic()
        self._lock = threading.Lock()
        self._async_lock = asyncio.Lock()

    def _refill(self, now: float) -> None:
        elapsed = now - self._last_refill
        if elapsed <= 0:
            return
        calls_per_second = self._cfg.calls_per_minute / 60.0
        self._tokens = min(float(self._cfg.burst_size), self._tokens + elapsed * calls_per_second)
        self._last_refill = now

    def acquire_sync(self) -> None:
        """Acquire a token, blocking if required."""
        while True:
            with self._lock:
                now = time.monotonic()
                self._refill(now)
                if self._tokens >= 1.0:
                    self._tokens -= 1.0
                    return
                calls_per_second = self._cfg.calls_per_minute / 60.0
                deficit = 1.0 - self._tokens
                sleep_seconds = deficit / calls_per_second if calls_per_second > 0 else 0.0
            time.sleep(max(0.0, sleep_seconds))

    async def acquire_async(self) -> None:
        """Acquire a token, awaiting if required."""
        while True:
            async with self._async_lock:
                now = time.monotonic()
                self._refill(now)
                if self._tokens >= 1.0:
                    self._tokens -= 1.0
                    return
                calls_per_second = self._cfg.calls_per_minute / 60.0
                deficit = 1.0 - self._tokens
                sleep_seconds = deficit / calls_per_second if calls_per_second > 0 else 0.0
            await asyncio.sleep(max(0.0, sleep_seconds))


__all__ = ["RateLimitConfig", "TokenBucketRateLimiter"]

