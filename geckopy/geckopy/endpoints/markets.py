"""Market-related endpoints."""

from __future__ import annotations

from typing import Optional, Sequence

from .._http import AsyncTransport, RequestSpec, SyncTransport
from ..models.market import CoinMarketSummary, MarketPagination


def _csv(values: Sequence[str]) -> str:
    """Convert a sequence of strings to CoinGecko comma-separated query format."""

    return ",".join(v.strip() for v in values if v.strip())


class MarketsEndpoint:
    """Synchronous handler for `/coins/markets`."""

    def __init__(self, transport: SyncTransport) -> None:
        self._transport = transport

    def list(
        self,
        *,
        vs_currency: str,
        ids: Optional[Sequence[str]] = None,
        page: int = 1,
        per_page: int = 100,
        order: Optional[str] = None,
        sparkline: bool = False,
    ) -> MarketPagination:
        """Get market data for multiple coins.

        Args:
            vs_currency: Target currency for market data (e.g. ``usd``).
            ids: Optional list of CoinGecko coin ids.
            page: Page number (1-indexed).
            per_page: Number of results per page.
            order: Optional ordering of results.
            sparkline: Whether to include sparkline data.

        Returns:
            Validated :class:`~geckopy.models.market.MarketPagination`.
        """

        params: dict[str, str | int | float] = {
            "vs_currency": vs_currency,
            "page": page,
            "per_page": per_page,
            "sparkline": str(sparkline).lower(),
        }
        if ids is not None:
            params["ids"] = _csv(ids)
        if order is not None:
            params["order"] = order

        spec = RequestSpec(method="GET", endpoint="/coins/markets", params=params, headers={})
        response = self._transport.request(spec=spec)
        payload = response.json()
        items = [CoinMarketSummary.model_validate(item) for item in payload]
        return MarketPagination(page=page, per_page=per_page, items=items, total=None)

    def list_all(
        self,
        *,
        vs_currency: str,
        ids: Optional[Sequence[str]] = None,
        per_page: int = 100,
        order: Optional[str] = None,
        sparkline: bool = False,
    ) -> list[CoinMarketSummary]:
        """Fetch all market pages for the given query parameters."""

        out: list[CoinMarketSummary] = []
        page = 1
        while True:
            page_result = self.list(
                vs_currency=vs_currency,
                ids=ids,
                page=page,
                per_page=per_page,
                order=order,
                sparkline=sparkline,
            )
            if not page_result.items:
                break
            out.extend(page_result.items)
            if len(page_result.items) < per_page:
                break
            page += 1
        return out


class AsyncMarketsEndpoint:
    """Asynchronous handler for `/coins/markets`."""

    def __init__(self, transport: AsyncTransport) -> None:
        self._transport = transport

    async def list(
        self,
        *,
        vs_currency: str,
        ids: Optional[Sequence[str]] = None,
        page: int = 1,
        per_page: int = 100,
        order: Optional[str] = None,
        sparkline: bool = False,
    ) -> MarketPagination:
        """Get market data for multiple coins (async)."""

        params: dict[str, str | int | float] = {
            "vs_currency": vs_currency,
            "page": page,
            "per_page": per_page,
            "sparkline": str(sparkline).lower(),
        }
        if ids is not None:
            params["ids"] = _csv(ids)
        if order is not None:
            params["order"] = order

        spec = RequestSpec(method="GET", endpoint="/coins/markets", params=params, headers={})
        response = await self._transport.request(spec=spec)
        payload = response.json()
        items = [CoinMarketSummary.model_validate(item) for item in payload]
        return MarketPagination(page=page, per_page=per_page, items=items, total=None)

    async def list_all(
        self,
        *,
        vs_currency: str,
        ids: Optional[Sequence[str]] = None,
        per_page: int = 100,
        order: Optional[str] = None,
        sparkline: bool = False,
    ) -> list[CoinMarketSummary]:
        """Fetch all market pages for the given query parameters (async)."""

        out: list[CoinMarketSummary] = []
        page = 1
        while True:
            page_result = await self.list(
                vs_currency=vs_currency,
                ids=ids,
                page=page,
                per_page=per_page,
                order=order,
                sparkline=sparkline,
            )
            if not page_result.items:
                break
            out.extend(page_result.items)
            if len(page_result.items) < per_page:
                break
            page += 1
        return out


__all__ = ["AsyncMarketsEndpoint", "MarketsEndpoint"]

