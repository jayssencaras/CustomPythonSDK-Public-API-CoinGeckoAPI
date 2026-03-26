"""Coin-related endpoints."""

from __future__ import annotations

from typing import Iterator, Literal, Sequence

from .._http import AsyncTransport, RequestSpec, SyncTransport
from ..models.coin import CoinDetail, CoinSummary, SimplePriceResponse
from ..models.market import OHLCSeries


def _bool_param(value: bool) -> str:
    """Convert a boolean to CoinGecko's expected query string format."""

    return "true" if value else "false"


def _csv(values: Sequence[str]) -> str:
    """Convert a sequence of strings to CoinGecko comma-separated query format."""

    return ",".join(v.strip() for v in values if v.strip())


CoinOhlcInterval = Literal["daily", "hourly"]


class _CoinsOHLCSubEndpoint:
    """Synchronous OHLC sub-endpoint for `/coins/{id}/ohlc/range`."""

    def __init__(self, transport: SyncTransport) -> None:
        self._transport = transport

    def get_range(
        self,
        coin_id: str,
        *,
        vs_currency: str,
        from_: str,
        to: str,
        interval: CoinOhlcInterval = "daily",
    ) -> OHLCSeries:
        """Fetch OHLC candlestick data for a coin.

        Args:
            coin_id: Coin ID (e.g. ``bitcoin``).
            vs_currency: Quote currency (e.g. ``usd``).
            from_: Start date or UNIX timestamp.
            to: End date or UNIX timestamp.
            interval: ``daily`` or ``hourly``.

        Returns:
            Validated OHLC series as a list of points.
        """

        params: dict[str, str | int | float] = {
            "vs_currency": vs_currency,
            "from": from_,
            "to": to,
            "interval": interval,
        }
        spec = RequestSpec(method="GET", endpoint="/coins/{id}/ohlc/range", params=params, headers={})
        # The upstream path is `/coins/{id}/ohlc/range`; substitute here.
        spec = RequestSpec(
            method=spec.method,
            endpoint=f"/coins/{coin_id}/ohlc/range",
            params=spec.params,
            headers=spec.headers,
        )
        response = self._transport.request(spec=spec)
        return OHLCSeries.model_validate(response.json())

    def get(
        self,
        coin_id: str,
        *,
        vs_currency: str,
        from_: str,
        to: str,
        interval: CoinOhlcInterval = "daily",
    ) -> OHLCSeries:
        """Alias for :meth:`get_range` (matches `/coins/{id}/ohlc` intent)."""

        return self.get_range(
            coin_id,
            vs_currency=vs_currency,
            from_=from_,
            to=to,
            interval=interval,
        )


class _AsyncCoinsOHLCSubEndpoint:
    """Asynchronous OHLC sub-endpoint for `/coins/{id}/ohlc/range`."""

    def __init__(self, transport: AsyncTransport) -> None:
        self._transport = transport

    async def get_range(
        self,
        coin_id: str,
        *,
        vs_currency: str,
        from_: str,
        to: str,
        interval: CoinOhlcInterval = "daily",
    ) -> OHLCSeries:
        """Fetch OHLC candlestick data for a coin (async)."""

        params: dict[str, str | int | float] = {
            "vs_currency": vs_currency,
            "from": from_,
            "to": to,
            "interval": interval,
        }
        spec = RequestSpec(method="GET", endpoint=f"/coins/{coin_id}/ohlc/range", params=params, headers={})
        response = await self._transport.request(spec=spec)
        return OHLCSeries.model_validate(response.json())

    async def get(
        self,
        coin_id: str,
        *,
        vs_currency: str,
        from_: str,
        to: str,
        interval: CoinOhlcInterval = "daily",
    ) -> OHLCSeries:
        """Alias for :meth:`get_range` (async)."""

        return await self.get_range(
            coin_id,
            vs_currency=vs_currency,
            from_=from_,
            to=to,
            interval=interval,
        )


class CoinsEndpoint:
    """Synchronous CoinGecko `/coins` endpoint group."""

    def __init__(self, transport: SyncTransport) -> None:
        self._transport = transport
        self._ohlc = _CoinsOHLCSubEndpoint(transport)

    @property
    def ohlc(self) -> _CoinsOHLCSubEndpoint:
        """Access OHLC data endpoint for `/coins/{id}/ohlc/range`."""

        return self._ohlc

    def list(self, *, include_platform: bool = False) -> list[CoinSummary]:
        """List all coins.

        Note:
            CoinGecko's `/coins/list` does not require pagination. This SDK
            provides `list_all()` to chunk results into pages.

        Args:
            include_platform: Whether to include platform-related information.

        Returns:
            A list of :class:`~geckopy.models.coin.CoinSummary` objects.
        """

        params: dict[str, str | int | float] = {}
        if include_platform:
            params["include_platform"] = _bool_param(include_platform)

        spec = RequestSpec(method="GET", endpoint="/coins/list", params=params, headers={})
        response = self._transport.request(spec=spec)
        return [CoinSummary.model_validate(item) for item in response.json()]

    def list_all(self, *, per_page: int = 250, include_platform: bool = False) -> Iterator[list[CoinSummary]]:
        """Iterate over all coins in fixed-size chunks (pagination helper).

        Args:
            per_page: Page size used by the SDK chunking helper.
            include_platform: Forwarded to :meth:`list`.

        Yields:
            Lists of :class:`~geckopy.models.coin.CoinSummary` items.
        """

        all_coins = self.list(include_platform=include_platform)
        for i in range(0, len(all_coins), per_page):
            yield all_coins[i : i + per_page]

    def get(
        self,
        coin_id: str,
        *,
        localization: bool = False,
        tickers: bool = False,
        market_data: bool = True,
        community_data: bool = False,
        developer_data: bool = False,
        sparkline: bool = False,
    ) -> CoinDetail:
        """Fetch full coin detail for a coin id.

        Args:
            coin_id: Coin ID (e.g. ``bitcoin``).
            localization: Include localization data.
            tickers: Include tickers data.
            market_data: Include market data.
            community_data: Include community data.
            developer_data: Include developer data.
            sparkline: Include 7-day sparkline data.

        Returns:
            Validated :class:`~geckopy.models.coin.CoinDetail`.
        """

        params: dict[str, str | int | float] = {
            "localization": _bool_param(localization),
            "tickers": _bool_param(tickers),
            "market_data": _bool_param(market_data),
            "community_data": _bool_param(community_data),
            "developer_data": _bool_param(developer_data),
            "sparkline": _bool_param(sparkline),
        }
        spec = RequestSpec(method="GET", endpoint=f"/coins/{coin_id}", params=params, headers={})
        response = self._transport.request(spec=spec)
        return CoinDetail.model_validate(response.json())


class AsyncCoinsEndpoint:
    """Asynchronous CoinGecko `/coins` endpoint group."""

    def __init__(self, transport: AsyncTransport) -> None:
        self._transport = transport
        self._ohlc = _AsyncCoinsOHLCSubEndpoint(transport)

    @property
    def ohlc(self) -> _AsyncCoinsOHLCSubEndpoint:
        """Access OHLC data endpoint for `/coins/{id}/ohlc/range`."""

        return self._ohlc

    async def list(self, *, include_platform: bool = False) -> list[CoinSummary]:
        """List all coins (async)."""

        params: dict[str, str | int | float] = {}
        if include_platform:
            params["include_platform"] = _bool_param(include_platform)

        spec = RequestSpec(method="GET", endpoint="/coins/list", params=params, headers={})
        response = await self._transport.request(spec=spec)
        return [CoinSummary.model_validate(item) for item in response.json()]

    async def list_all(
        self, *, per_page: int = 250, include_platform: bool = False
    ) -> list[list[CoinSummary]]:
        """Fetch and chunk all coins (async helper).

        Yields pages in lists because async iterators are harder to use in tests.
        """

        all_coins = await self.list(include_platform=include_platform)
        pages: list[list[CoinSummary]] = []
        for i in range(0, len(all_coins), per_page):
            pages.append(all_coins[i : i + per_page])
        return pages

    async def get(
        self,
        coin_id: str,
        *,
        localization: bool = False,
        tickers: bool = False,
        market_data: bool = True,
        community_data: bool = False,
        developer_data: bool = False,
        sparkline: bool = False,
    ) -> CoinDetail:
        """Fetch full coin detail for a coin id (async)."""

        params: dict[str, str | int | float] = {
            "localization": _bool_param(localization),
            "tickers": _bool_param(tickers),
            "market_data": _bool_param(market_data),
            "community_data": _bool_param(community_data),
            "developer_data": _bool_param(developer_data),
            "sparkline": _bool_param(sparkline),
        }
        spec = RequestSpec(method="GET", endpoint=f"/coins/{coin_id}", params=params, headers={})
        response = await self._transport.request(spec=spec)
        return CoinDetail.model_validate(response.json())


class SimplePriceEndpoint:
    """Synchronous handler for `/simple/price`."""

    def __init__(self, transport: SyncTransport) -> None:
        self._transport = transport

    def price(
        self,
        ids: Sequence[str],
        *,
        vs_currencies: Sequence[str],
        include_24hr_change: bool = False,
        include_last_updated_at: bool = False,
    ) -> SimplePriceResponse:
        """Lookup prices for one or more coins.

        Args:
            ids: Coin IDs to query (preferred lookup).
            vs_currencies: Target quote currencies.
            include_24hr_change: Include 24h price change percentage.
            include_last_updated_at: Include last updated timestamp.

        Returns:
            Validated :class:`~geckopy.models.coin.SimplePriceResponse`.
        """

        params: dict[str, str | int | float] = {
            "ids": _csv(ids),
            "vs_currencies": _csv(vs_currencies),
            "include_24hr_change": _bool_param(include_24hr_change),
            "include_last_updated_at": _bool_param(include_last_updated_at),
        }
        spec = RequestSpec(method="GET", endpoint="/simple/price", params=params, headers={})
        response = self._transport.request(spec=spec)
        return SimplePriceResponse.model_validate(response.json())


class AsyncSimplePriceEndpoint:
    """Asynchronous handler for `/simple/price`."""

    def __init__(self, transport: AsyncTransport) -> None:
        self._transport = transport

    async def price(
        self,
        ids: Sequence[str],
        *,
        vs_currencies: Sequence[str],
        include_24hr_change: bool = False,
        include_last_updated_at: bool = False,
    ) -> SimplePriceResponse:
        """Lookup prices for one or more coins (async)."""

        params: dict[str, str | int | float] = {
            "ids": _csv(ids),
            "vs_currencies": _csv(vs_currencies),
            "include_24hr_change": _bool_param(include_24hr_change),
            "include_last_updated_at": _bool_param(include_last_updated_at),
        }
        spec = RequestSpec(method="GET", endpoint="/simple/price", params=params, headers={})
        response = await self._transport.request(spec=spec)
        return SimplePriceResponse.model_validate(response.json())


__all__ = [
    "AsyncCoinsEndpoint",
    "AsyncSimplePriceEndpoint",
    "CoinsEndpoint",
    "CoinOhlcInterval",
    "SimplePriceEndpoint",
]

