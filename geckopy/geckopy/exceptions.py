"""SDK exceptions for CoinGecko API errors.

All exceptions inherit from :class:`~geckopy.exceptions.GeckoError` and include
``request_id`` and ``status_code`` attributes for observability.
"""

from __future__ import annotations

from typing import Optional


class GeckoError(Exception):
    """Base class for all SDK errors.

    Args:
        message: Human readable error message.
        request_id: Request identifier returned by the upstream API (if any).
        status_code: HTTP status code that caused the error.
    """

    message: str
    request_id: Optional[str]
    status_code: Optional[int]

    def __init__(
        self,
        *,
        message: str,
        request_id: Optional[str],
        status_code: Optional[int],
    ) -> None:
        super().__init__(message)
        self.message = message
        self.request_id = request_id
        self.status_code = status_code

    def __str__(self) -> str:  # pragma: no cover - trivial
        return self.message


class RateLimitError(GeckoError):
    """Raised when CoinGecko responds with HTTP 429 (rate limiting).

    Args:
        message: Human readable error message.
        request_id: Request identifier returned by the upstream API (if any).
        status_code: HTTP status code that caused the error.
        retry_after: Retry delay in seconds (if available).
    """

    def __init__(
        self,
        *,
        message: str,
        request_id: Optional[str],
        status_code: Optional[int],
        retry_after: Optional[int],
    ) -> None:
        super().__init__(message=message, request_id=request_id, status_code=status_code)
        self.retry_after: Optional[int] = retry_after


class NotFoundError(GeckoError):
    """Raised when CoinGecko responds with HTTP 404 (not found)."""


class GeckoServerError(GeckoError):
    """Raised when CoinGecko responds with 5xx errors."""


class GeckoConnectionError(GeckoError):
    """Raised when a network error occurs during request execution."""

