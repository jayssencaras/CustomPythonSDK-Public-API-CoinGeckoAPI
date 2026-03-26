from __future__ import annotations

import httpx
import pytest
import respx

from geckopy import GeckoClient
from geckopy.async_client import AsyncGeckoClient
from geckopy.exceptions import GeckoConnectionError, GeckoServerError, NotFoundError, RateLimitError
from geckopy.models import CoinDetail, OHLCSeries, PingResponse


BASE_URL = "https://api.coingecko.com/api/v3"


def test_ping_happy_path_sync(mock_client: respx.MockRouter) -> None:
    """`/ping` returns validated response."""

    mock_client.get(f"{BASE_URL}/ping").respond(200, json={"gecko_says": "pong"})

    with GeckoClient(rate_limit_calls_per_minute=10_000) as client:
        resp = client.ping.check()

    assert isinstance(resp, PingResponse)
    assert resp.gecko_says == "pong"


@pytest.mark.asyncio
async def test_ping_happy_path_async(mock_async_client: respx.MockRouter) -> None:
    """Async `/ping` returns validated response."""

    mock_async_client.get(f"{BASE_URL}/ping").respond(200, json={"gecko_says": "pong"})

    async with AsyncGeckoClient(rate_limit_calls_per_minute=10_000) as client:
        resp = await client.ping.check()

    assert isinstance(resp, PingResponse)
    assert resp.gecko_says == "pong"


def test_coins_list_pagination_helper(mock_client: respx.MockRouter, sample_coin_response: dict[str, object]) -> None:
    """`coins.list_all()` chunks `/coins/list` results."""

    payload = [
        {"id": f"coin{i}", "symbol": f"c{i}", "name": f"Coin {i}"} for i in range(5)
    ]
    mock_client.get(f"{BASE_URL}/coins/list").respond(200, json=payload)

    with GeckoClient(rate_limit_calls_per_minute=10_000) as client:
        pages = list(client.coins.list_all(per_page=2))

    assert len(pages) == 3
    assert [len(p) for p in pages] == [2, 2, 1]
    assert pages[0][0].id == "coin0"


def test_coins_get_happy_path_sync(
    mock_client: respx.MockRouter,
    sample_coin_response: dict[str, object],
) -> None:
    """`coins.get()` validates `/coins/{id}` responses."""

    coin_payload = sample_coin_response
    route = mock_client.get(f"{BASE_URL}/coins/bitcoin").match_query(
        {
            "localization": "false",
            "tickers": "false",
            "market_data": "true",
            "community_data": "false",
            "developer_data": "false",
            "sparkline": "false",
        }
    )
    route.respond(200, json=coin_payload)

    with GeckoClient(rate_limit_calls_per_minute=10_000) as client:
        detail = client.coins.get("bitcoin")

    assert isinstance(detail, CoinDetail)
    assert detail.id == "bitcoin"
    assert detail.market_data is not None
    assert detail.market_data.current_price["usd"] == 50000.0

    dumped = detail.to_dict()
    assert dumped["id"] == "bitcoin"
    assert dumped["market_data"]["current_price"]["usd"] == 50000.0

    try:
        import pandas as pd  # type: ignore
    except ImportError:
        with pytest.raises(ImportError):
            detail.to_dataframe()
    else:
        df = detail.to_dataframe()
        assert isinstance(df, pd.DataFrame)


def test_coins_get_not_found(mock_client: respx.MockRouter) -> None:
    """`404` maps to `NotFoundError`."""

    mock_client.get(f"{BASE_URL}/coins/missing").respond(404, json={"error": "not found"})

    with GeckoClient(rate_limit_calls_per_minute=10_000, retries=0) as client:
        with pytest.raises(NotFoundError):
            client.coins.get("missing")


def test_coins_ohlc_happy_path_sync(mock_client: respx.MockRouter) -> None:
    """`coins.ohlc.get_range()` returns validated OHLC series."""

    payload = [
        [1710000000, 50000.0, 51000.0, 49500.0, 50500.0],
        [1710003600, 50500.0, 51200.0, 50100.0, 51000.0],
    ]
    mock_client.get(f"{BASE_URL}/coins/bitcoin/ohlc/range").match_query(
        {"vs_currency": "usd", "from": "2024-01-01", "to": "2024-01-02", "interval": "daily"}
    ).respond(200, json=payload)

    with GeckoClient(rate_limit_calls_per_minute=10_000) as client:
        series = client.coins.ohlc.get(
            "bitcoin",
            vs_currency="usd",
            from_="2024-01-01",
            to="2024-01-02",
            interval="daily",
        )

    assert isinstance(series, OHLCSeries)
    assert len(series.root) == 2
    assert series.root[0].close == 50500.0

    try:
        import pandas as pd  # type: ignore
    except ImportError:
        with pytest.raises(ImportError):
            series.to_dataframe()
    else:
        df = series.to_dataframe()
        assert isinstance(df, pd.DataFrame)


def test_simple_price_rate_limit_429_exception_includes_retry_after(
    mock_client: respx.MockRouter,
) -> None:
    """`429` maps to `RateLimitError` with retry_after when available."""

    mock_client.get(f"{BASE_URL}/simple/price").respond(
        429,
        json={"error": "rate limit"},
        headers={"retry-after": "5", "x-request-id": "req-123"},
    )

    with GeckoClient(rate_limit_calls_per_minute=10_000, retries=0) as client:
        with pytest.raises(RateLimitError) as excinfo:
            client.simple.price(["bitcoin"], vs_currencies=["usd"])

    err = excinfo.value
    assert err.status_code == 429
    assert err.request_id == "req-123"
    assert err.retry_after == 5


def test_simple_price_retries_on_server_error(mock_client: respx.MockRouter) -> None:
    """Transient `5xx` errors are retried."""

    responses = [
        httpx.Response(500, json={"error": "server"}),
        httpx.Response(200, json={"bitcoin": {"usd": 50000.0}}),
    ]
    mock_client.get(f"{BASE_URL}/simple/price").mock(side_effect=responses)

    with GeckoClient(rate_limit_calls_per_minute=10_000, retries=1) as client:
        resp = client.simple.price(["bitcoin"], vs_currencies=["usd"])

    assert resp.root["bitcoin"].root["usd"] == 50000.0


def test_simple_price_server_error_maps_to_gecko_server_error(mock_client: respx.MockRouter) -> None:
    """`5xx` maps to `GeckoServerError` when retries are exhausted."""

    mock_client.get(f"{BASE_URL}/simple/price").respond(500, json={"error": "server"})

    with GeckoClient(rate_limit_calls_per_minute=10_000, retries=0) as client:
        with pytest.raises(GeckoServerError):
            client.simple.price(["bitcoin"], vs_currencies=["usd"])


def test_network_error_maps_to_connection_error(mock_client: respx.MockRouter) -> None:
    """Network errors map to `GeckoConnectionError`."""

    url = f"{BASE_URL}/simple/price"
    request = httpx.Request("GET", url)
    mock_client.get(url).mock(
        side_effect=httpx.ConnectError("boom", request=request)
    )

    with GeckoClient(rate_limit_calls_per_minute=10_000, retries=0) as client:
        with pytest.raises(GeckoConnectionError):
            client.simple.price(["bitcoin"], vs_currencies=["usd"])


@pytest.mark.asyncio
async def test_coins_get_happy_path_async(
    mock_async_client: respx.MockRouter, sample_coin_response: dict[str, object]
) -> None:
    """Async `coins.get()` validates `/coins/{id}` responses."""

    route = mock_async_client.get(f"{BASE_URL}/coins/bitcoin").match_query(
        {
            "localization": "false",
            "tickers": "false",
            "market_data": "true",
            "community_data": "false",
            "developer_data": "false",
            "sparkline": "false",
        }
    )
    route.respond(200, json=sample_coin_response)

    async with AsyncGeckoClient(rate_limit_calls_per_minute=10_000) as client:
        detail = await client.coins.get("bitcoin")

    assert isinstance(detail, CoinDetail)
    assert detail.id == "bitcoin"
    assert detail.market_data is not None
    assert detail.market_data.current_price["usd"] == 50000.0


@pytest.mark.asyncio
async def test_simple_price_async_rate_limit_429(mock_async_client: respx.MockRouter) -> None:
    """Async `429` maps to `RateLimitError`."""

    mock_async_client.get(f"{BASE_URL}/simple/price").respond(
        429,
        json={"error": "rate limit"},
        headers={"retry-after": "7", "x-request-id": "req-456"},
    )

    async with AsyncGeckoClient(rate_limit_calls_per_minute=10_000, retries=0) as client:
        with pytest.raises(RateLimitError) as excinfo:
            await client.simple.price(["bitcoin"], vs_currencies=["usd"])

    err = excinfo.value
    assert err.status_code == 429
    assert err.request_id == "req-456"
    assert err.retry_after == 7


@pytest.mark.asyncio
async def test_simple_price_async_retries_on_server_error(mock_async_client: respx.MockRouter) -> None:
    """Async transient `5xx` errors are retried."""

    responses = [
        httpx.Response(502, json={"error": "bad gateway"}),
        httpx.Response(200, json={"bitcoin": {"usd": 50000.0}}),
    ]
    mock_async_client.get(f"{BASE_URL}/simple/price").mock(side_effect=responses)

    async with AsyncGeckoClient(rate_limit_calls_per_minute=10_000, retries=1) as client:
        resp = await client.simple.price(["bitcoin"], vs_currencies=["usd"])

    assert resp.root["bitcoin"].root["usd"] == 50000.0


@pytest.mark.asyncio
async def test_coins_list_all_pagination_helper_async(
    mock_async_client: respx.MockRouter,
) -> None:
    """Async `coins.list_all()` chunks `/coins/list` results."""

    payload = [
        {"id": f"coin{i}", "symbol": f"c{i}", "name": f"Coin {i}"} for i in range(5)
    ]
    mock_async_client.get(f"{BASE_URL}/coins/list").respond(200, json=payload)

    async with AsyncGeckoClient(rate_limit_calls_per_minute=10_000) as client:
        pages = await client.coins.list_all(per_page=2)

    assert len(pages) == 3
    assert [len(p) for p in pages] == [2, 2, 1]
    assert pages[0][0].id == "coin0"


@pytest.mark.asyncio
async def test_coins_ohlc_happy_path_async(mock_async_client: respx.MockRouter) -> None:
    """Async `coins.ohlc.get_range()` returns validated OHLC series."""

    payload = [
        [1710000000, 50000.0, 51000.0, 49500.0, 50500.0],
        [1710003600, 50500.0, 51200.0, 50100.0, 51000.0],
    ]
    mock_async_client.get(f"{BASE_URL}/coins/bitcoin/ohlc/range").match_query(
        {"vs_currency": "usd", "from": "2024-01-01", "to": "2024-01-02", "interval": "daily"}
    ).respond(200, json=payload)

    async with AsyncGeckoClient(rate_limit_calls_per_minute=10_000) as client:
        series = await client.coins.ohlc.get(
            "bitcoin",
            vs_currency="usd",
            from_="2024-01-01",
            to="2024-01-02",
            interval="daily",
        )

    assert isinstance(series, OHLCSeries)
    assert len(series.root) == 2


@pytest.mark.asyncio
async def test_network_error_async_maps_to_connection_error(
    mock_async_client: respx.MockRouter,
) -> None:
    """Async network errors map to `GeckoConnectionError`."""

    url = f"{BASE_URL}/simple/price"
    request = httpx.Request("GET", url)
    mock_async_client.get(url).mock(side_effect=httpx.ConnectError("boom-async", request=request))

    async with AsyncGeckoClient(rate_limit_calls_per_minute=10_000, retries=0) as client:
        with pytest.raises(GeckoConnectionError):
            await client.simple.price(["bitcoin"], vs_currencies=["usd"])

