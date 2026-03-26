"""Shared pytest fixtures for the geckopy SDK."""

from __future__ import annotations

from typing import Generator

import pytest
import respx


@pytest.fixture
def mock_client() -> Generator[respx.MockRouter, None, None]:
    """Create a respx mock router for synchronous client tests."""
    with respx.mock(assert_all_called=False) as router:
        yield router


@pytest.fixture
def mock_async_client() -> Generator[respx.MockRouter, None, None]:
    """Create a respx mock router for asynchronous client tests."""
    with respx.mock(assert_all_called=False) as router:
        yield router


@pytest.fixture
def sample_coin_response() -> dict[str, object]:
    """Sample JSON payload for `/coins/{id}` responses."""

    return {
        "id": "bitcoin",
        "symbol": "btc",
        "name": "Bitcoin",
        "market_cap_rank": 1,
        "market_data": {
            "current_price": {"usd": 50000.0, "eur": 45000.0},
            "market_cap": {"usd": 900000000.0, "eur": 800000000.0},
            "total_volume": {"usd": 100000000.0, "eur": 90000000.0},
        },
    }

