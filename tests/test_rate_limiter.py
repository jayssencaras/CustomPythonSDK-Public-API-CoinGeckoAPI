"""Unit tests for the token bucket rate limiter."""

from __future__ import annotations

import asyncio
import time

import pytest

from geckopy.rate_limiter import TokenBucketRateLimiter


def test_token_bucket_rate_limiter_sync_waits_when_depleted(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ensure sync acquire sleeps when tokens are exhausted."""

    # Sequence of monotonic() values:
    # - init: 0.0
    # - acquire #1: 0.0
    # - acquire #2: 0.0 (depleted)
    # - acquire #2 retry: 1.0 (refilled)
    times = iter([0.0, 0.0, 0.0, 1.0])
    monkeypatch.setattr(time, "monotonic", lambda: next(times))

    sleep_calls: list[float] = []

    def fake_sleep(seconds: float) -> None:
        sleep_calls.append(seconds)

    monkeypatch.setattr(time, "sleep", fake_sleep)

    limiter = TokenBucketRateLimiter(calls_per_minute=60, burst_size=1)
    limiter.acquire_sync()
    limiter.acquire_sync()

    assert len(sleep_calls) == 1
    assert pytest.approx(sleep_calls[0], rel=1e-6) == 1.0


@pytest.mark.asyncio
async def test_token_bucket_rate_limiter_async_waits_when_depleted(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ensure async acquire awaits when tokens are exhausted."""

    times = iter([0.0, 0.0, 0.0, 1.0])
    monkeypatch.setattr(time, "monotonic", lambda: next(times))

    sleep_calls: list[float] = []

    async def fake_async_sleep(seconds: float) -> None:
        sleep_calls.append(seconds)

    monkeypatch.setattr(asyncio, "sleep", fake_async_sleep)

    limiter = TokenBucketRateLimiter(calls_per_minute=60, burst_size=1)
    await limiter.acquire_async()
    await limiter.acquire_async()

    assert len(sleep_calls) == 1
    assert pytest.approx(sleep_calls[0], rel=1e-6) == 1.0

