from __future__ import annotations

import httpx
import pytest
import respx

from geckopy import GeckoClient
from geckopy.async_client import AsyncGeckoClient
from geckopy.models import CoinMarketSummary, SimplePriceResponse


BASE_URL = "https://api.coingecko.com/api/v3"


def test_coins_markets_list_happy_path_sync(mock_client: respx.MockRouter) -> None:
    """`coins/markets` returns a validated pagination wrapper."""

    payload = [
        {
            "id": "bitcoin",
            "symbol": "btc",
            "name": "Bitcoin",
            "current_price": 50000.0,
            "market_cap": 900000000.0,
            "total_volume": 100000000.0,
        },
        {
            "id": "ethereum",
            "symbol": "eth",
            "name": "Ethereum",
            "current_price": 3000.0,
            "market_cap": 400000000.0,
            "total_volume": 50000000.0,
        },
    ]

    mock_client.get(f"{BASE_URL}/coins/markets").match_query(
        {"vs_currency": "usd", "page": 1, "per_page": 2, "sparkline": "false"}
    ).respond(200, json=payload)

    with GeckoClient(rate_limit_calls_per_minute=10_000) as client:
        page = client.markets.list(vs_currency="usd", page=1, per_page=2)

    assert page.page == 1
    assert page.per_page == 2
    assert len(page.items) == 2
    assert isinstance(page.items[0], CoinMarketSummary)
    assert page.items[0].current_price == 50000.0

    dumped = page.to_dict()
    assert dumped["page"] == 1
    assert dumped["per_page"] == 2

    try:
        import pandas as pd  # type: ignore
    except ImportError:
        with pytest.raises(ImportError):
            page.to_dataframe()
    else:
        df = page.to_dataframe()
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 2


def test_coins_markets_list_all_pagination_helper(mock_client: respx.MockRouter) -> None:
    """`markets.list_all()` fetches subsequent pages until a short page."""

    page1 = [
        {"id": "c1", "symbol": "c1", "name": "Coin 1", "current_price": 1.0},
        {"id": "c2", "symbol": "c2", "name": "Coin 2", "current_price": 2.0},
    ]
    page2 = [
        {"id": "c3", "symbol": "c3", "name": "Coin 3", "current_price": 3.0},
    ]

    mock_client.get(f"{BASE_URL}/coins/markets").match_query(
        {"vs_currency": "usd", "page": 1, "per_page": 2, "sparkline": "false"}
    ).respond(200, json=page1)
    mock_client.get(f"{BASE_URL}/coins/markets").match_query(
        {"vs_currency": "usd", "page": 2, "per_page": 2, "sparkline": "false"}
    ).respond(200, json=page2)

    with GeckoClient(rate_limit_calls_per_minute=10_000) as client:
        items = client.markets.list_all(vs_currency="usd", per_page=2)

    assert [c.id for c in items] == ["c1", "c2", "c3"]
    assert mock_client.calls.call_count == 2


def test_simple_price_parametrized_coin_currency_pairs(mock_client: respx.MockRouter) -> None:
    """`simple.price` returns correct values for each coin/currency pair."""

    ids = ["bitcoin", "ethereum"]
    vs = ["usd", "eur"]

    mock_client.get(f"{BASE_URL}/simple/price").match_query(
        {
            "ids": "bitcoin,ethereum",
            "vs_currencies": "usd,eur",
            "include_24hr_change": "false",
            "include_last_updated_at": "false",
        }
    ).respond(
        200,
        json={
            "bitcoin": {"usd": 50000.0, "eur": 45000.0},
            "ethereum": {"usd": 3000.0, "eur": 2800.0},
        },
    )

    with GeckoClient(rate_limit_calls_per_minute=10_000) as client:
        resp = client.simple.price(ids, vs_currencies=vs)

    assert isinstance(resp, SimplePriceResponse)
    assert set(resp.root.keys()) == {"bitcoin", "ethereum"}

    expected = {
        ("bitcoin", "usd"): 50000.0,
        ("bitcoin", "eur"): 45000.0,
        ("ethereum", "usd"): 3000.0,
        ("ethereum", "eur"): 2800.0,
    }

    for coin_id in ids:
        for currency in vs:
            assert resp.root[coin_id].root[currency] == expected[(coin_id, currency)]

    dumped = resp.to_dict()
    assert "bitcoin" in dumped

    try:
        import pandas as pd  # type: ignore
    except ImportError:
        with pytest.raises(ImportError):
            resp.to_dataframe()
    else:
        df = resp.to_dataframe()
        assert isinstance(df, pd.DataFrame)


@pytest.mark.asyncio
async def test_simple_price_async_happy_path(mock_async_client: respx.MockRouter) -> None:
    """Async `simple.price` returns validated model."""

    mock_async_client.get(f"{BASE_URL}/simple/price").match_query(
        {
            "ids": "bitcoin",
            "vs_currencies": "usd",
            "include_24hr_change": "false",
            "include_last_updated_at": "false",
        }
    ).respond(200, json={"bitcoin": {"usd": 50000.0}})

    async with AsyncGeckoClient(rate_limit_calls_per_minute=10_000) as client:
        resp = await client.simple.price(["bitcoin"], vs_currencies=["usd"])

    assert resp.root["bitcoin"].root["usd"] == 50000.0


@pytest.mark.asyncio
async def test_coins_markets_list_happy_path_async(mock_async_client: respx.MockRouter) -> None:
    """Async `coins/markets` returns validated pagination wrapper."""

    payload = [
        {
            "id": "bitcoin",
            "symbol": "btc",
            "name": "Bitcoin",
            "current_price": 50000.0,
        }
    ]

    mock_async_client.get(f"{BASE_URL}/coins/markets").match_query(
        {"vs_currency": "usd", "page": 1, "per_page": 1, "sparkline": "false"}
    ).respond(200, json=payload)

    async with AsyncGeckoClient(rate_limit_calls_per_minute=10_000) as client:
        page = await client.markets.list(vs_currency="usd", page=1, per_page=1)

    assert page.page == 1
    assert page.per_page == 1
    assert len(page.items) == 1
    assert next(iter(page)).id == "bitcoin"

