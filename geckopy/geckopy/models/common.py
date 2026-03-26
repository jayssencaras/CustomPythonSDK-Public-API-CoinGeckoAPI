"""Shared SDK models and helper types."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Generic, Optional, TypeVar, cast

from typing import Annotated

from pydantic import StringConstraints

from pydantic import BaseModel, ConfigDict, Field
from pydantic import field_validator

T = TypeVar("T")


Currency = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=10)]


class Pagination(BaseModel, Generic[T]):
    """Pagination metadata returned by some endpoints.

    CoinGecko's API responses vary by endpoint; this model is used by the SDK
    to provide consistent pagination semantics.

    Attributes:
        page: 1-indexed page number (if supported by the endpoint).
        per_page: Number of items per page.
        items: Items for the current page.
        total: Total items if provided by the upstream API.
    """

    model_config = ConfigDict(extra="ignore")

    page: int = 1
    per_page: int
    items: list[T]
    total: Optional[int] = None

    @field_validator("page", mode="before")
    @classmethod
    def _coerce_page(cls, value: object) -> int:
        """Ensure page is always an int >= 1."""
        page = int(value)  # raises if invalid
        if page < 1:
            raise ValueError("page must be >= 1")
        return page

    @field_validator("per_page", mode="before")
    @classmethod
    def _coerce_per_page(cls, value: object) -> int:
        """Ensure per_page is always an int >= 1."""
        per_page = int(value)
        if per_page < 1:
            raise ValueError("per_page must be >= 1")
        return per_page

    def to_dict(self) -> dict[str, object]:
        """Convert the model to a plain dictionary."""
        return self.model_dump()

    def __iter__(self) -> Iterator[T]:
        """Iterate over pagination items directly."""
        return iter(self.items)

    def to_dataframe(self) -> "object":
        """Convert pagination items to a pandas DataFrame.

        Raises:
            ImportError: If pandas is not installed.
        """

        try:
            import pandas as pd  # type: ignore
        except ImportError as exc:  # pragma: no cover
            raise ImportError(
                "pandas is required for to_dataframe(). Install geckopy[pandas]."
            ) from exc

        # The underlying item type `T` is expected to be a Pydantic model that
        # implements `model_dump()`.
        rows: list[dict[str, object]] = []
        for item in self.items:
            dumped = getattr(item, "model_dump")()  # type: ignore[attr-defined]
            rows.append(cast(dict[str, object], dumped))
        return pd.DataFrame(rows)


class ToDataFrameMixin:
    """Convenience methods for converting models to dict/dataframe."""

    def to_dict(self) -> object:
        """Convert the model to a plain dictionary."""
        # Pydantic BaseModel subclasses provide `model_dump`.
        dumped = self.model_dump()  # type: ignore[attr-defined]
        return dumped

    def to_dataframe(self) -> "object":
        """Convert the model to a pandas DataFrame.

        Raises:
            ImportError: If pandas is not installed.
        """

        try:
            import pandas as pd  # type: ignore
        except ImportError as exc:  # pragma: no cover
            raise ImportError(
                "pandas is required for to_dataframe(). Install geckopy[pandas]."
            ) from exc

        return pd.DataFrame([self.to_dict()])


class PingResponse(BaseModel, ToDataFrameMixin):
    """Response from CoinGecko's `/ping` endpoint."""

    model_config = ConfigDict(extra="ignore")

    gecko_says: str = Field(..., alias="gecko_says")


__all__ = ["Currency", "Pagination", "PingResponse", "ToDataFrameMixin"]

