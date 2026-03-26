"""Pydantic response models for coin-related endpoints."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, RootModel, field_validator

from .common import ToDataFrameMixin
from .market import MarketData, OHLCSeries


class CoinSummary(BaseModel, ToDataFrameMixin):
    """A single coin entry from the `/coins/list` endpoint."""

    model_config = ConfigDict(extra="ignore")

    id: str
    symbol: str
    name: str


class CoinDetail(BaseModel, ToDataFrameMixin):
    """Full coin detail from the `/coins/{id}` endpoint.

    The response is large; the SDK focuses on validated top-level identity and
    the nested `market_data` object.
    """

    model_config = ConfigDict(extra="ignore")

    id: str
    symbol: str
    name: str
    market_cap_rank: Optional[int] = None
    market_data: Optional[MarketData] = None


class CoinOHLC(BaseModel, ToDataFrameMixin):
    """Container for the OHLC response."""

    model_config = ConfigDict(extra="ignore")

    ohlc: OHLCSeries


class SimplePriceCoinData(RootModel[dict[str, float | None]], ToDataFrameMixin):
    """Mapping of currency -> price for a single coin."""

    root: dict[str, float | None]

    @field_validator("root", mode="before")
    @classmethod
    def _coerce_root(cls, value: object) -> dict[str, float | None]:
        if not isinstance(value, dict):
            return {}
        out: dict[str, float | None] = {}
        for k, v in value.items():
            if v is None:
                out[str(k)] = None
            else:
                out[str(k)] = float(v)
        return out


class SimplePriceResponse(RootModel[dict[str, SimplePriceCoinData]], ToDataFrameMixin):
    """Response from `/simple/price` keyed by coin id."""

    root: dict[str, SimplePriceCoinData]


__all__ = [
    "CoinDetail",
    "CoinOHLC",
    "CoinSummary",
    "SimplePriceCoinData",
    "SimplePriceResponse",
]

