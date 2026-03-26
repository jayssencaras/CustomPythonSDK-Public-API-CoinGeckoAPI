"""Health check endpoint."""

from __future__ import annotations

from .._http import RequestSpec, SyncTransport, AsyncTransport
from ..models.common import PingResponse


class PingEndpoint:
    """Synchronous handler for the `/ping` endpoint."""

    def __init__(self, transport: SyncTransport) -> None:
        """Create a ping endpoint."""
        self._transport = transport

    def check(self) -> PingResponse:
        """Check CoinGecko API health.

        Returns:
            A validated :class:`~geckopy.models.common.PingResponse`.
        """
        params: dict[str, str | int | float] = {}
        spec = RequestSpec(method="GET", endpoint="/ping", params=params, headers={})
        response = self._transport.request(spec=spec)
        payload = response.json()
        return PingResponse.model_validate(payload)


class AsyncPingEndpoint:
    """Asynchronous handler for the `/ping` endpoint."""

    def __init__(self, transport: AsyncTransport) -> None:
        """Create an async ping endpoint."""
        self._transport = transport

    async def check(self) -> PingResponse:
        """Check CoinGecko API health.

        Returns:
            A validated :class:`~geckopy.models.common.PingResponse`.
        """
        params: dict[str, str | int | float] = {}
        spec = RequestSpec(method="GET", endpoint="/ping", params=params, headers={})
        response = await self._transport.request(spec=spec)
        payload = response.json()
        return PingResponse.model_validate(payload)


__all__ = ["PingEndpoint", "AsyncPingEndpoint"]

