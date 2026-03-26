"""Pydantic response models for market-related endpoints."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, RootModel, field_validator

from .common import Currency, Pagination, ToDataFrameMixin


class MarketData(BaseModel, ToDataFrameMixin):
    """Market data nested inside coin detail responses.

    CoinGecko returns currency maps keyed by lower-case ISO currency codes.
    This model validates those maps while ignoring undocumented fields.
    """

    model_config = ConfigDict(extra="ignore")

    current_price: dict[Currency, float] = Field(default_factory=dict)
    market_cap: Optional[dict[Currency, float]] = None
    total_volume: Optional[dict[Currency, float]] = None

    @field_validator("current_price", mode="before")
    @classmethod
    def _coerce_price_map(cls, value: object) -> dict[Currency, float]:
        """Coerce numeric values to floats."""
        if not isinstance(value, dict):
            return {}
        out: dict[Currency, float] = {}
        for k, v in value.items():
            if v is None:
                continue
            out[str(k)] = float(v)
        return out

    @field_validator("market_cap", "total_volume", mode="before")
    @classmethod
    def _coerce_optional_map(
        cls, value: object
    ) -> Optional[dict[Currency, float]]:
        if value is None:
            return None
        if not isinstance(value, dict):
            return None
        out: dict[Currency, float] = {}
        for k, v in value.items():
            if v is None:
                continue
            out[str(k)] = float(v)
        return out or None


class CoinMarketSummary(BaseModel, ToDataFrameMixin):
    """A single coin entry from the `/coins/markets` endpoint."""

    model_config = ConfigDict(extra="ignore")

    id: str
    symbol: str
    name: str

    current_price: Optional[float] = None
    market_cap: Optional[float] = None
    total_volume: Optional[float] = None

    high_24h: Optional[float] = None
    low_24h: Optional[float] = None
    price_change_percentage_24h: Optional[float] = None


class MarketPagination(Pagination[CoinMarketSummary]):
    """SDK pagination wrapper for the `/coins/markets` endpoint."""

    model_config = ConfigDict(extra="ignore")


class OHLCPoint(BaseModel):
    """Single OHLC candlestick point from the OHLC range endpoint."""

    timestamp: int
    open: float
    high: float
    low: float
    close: float


class OHLCSeries(RootModel[list[OHLCPoint]], ToDataFrameMixin):
    """A list of OHLC points returned by `/coins/{id}/ohlc/range`."""

    root: list[OHLCPoint]

    @field_validator("root", mode="before")
    @classmethod
    def _coerce_root(cls, value: object) -> list[dict[str, float | int]]:
        if value is None:
            return []
        if not isinstance(value, list):
            return []
        out: list[dict[str, float | int]] = []
        for item in value:
            if (
                isinstance(item, (list, tuple))
                and len(item) == 5
                and all(isinstance(x, (int, float)) for x in item)
            ):
                # CoinGecko order: [timestamp, open, high, low, close]
                out.append(
                    {
                        "timestamp": int(item[0]),
                        "open": float(item[1]),
                        "high": float(item[2]),
                        "low": float(item[3]),
                        "close": float(item[4]),
                    }
                )
        return out


__all__ = [
    "CoinMarketSummary",
    "MarketData",
    "MarketPagination",
    "OHLCPoint",
    "OHLCSeries",
]

