from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from typing import TYPE_CHECKING, Any, Literal, overload

from typing_extensions import Unpack

from ..models import Network, NetworkPricing, StationFull, StationSparse, StationSummary
from ..pagination import AsyncPage, Page, Response
from ..params import NetworkListParams, StationListParams
from ._util import seg, station_model

if TYPE_CHECKING:
    from ..client import AsyncYonga, Yonga

_PATH = "/charging-networks"


class Networks:
    def __init__(self, client: Yonga) -> None:
        self._client = client

    def list(self, **params: Unpack[NetworkListParams]) -> Page[Network]:
        """``GET /charging-networks``: list and search operators. ``search_term`` is accent-insensitive."""
        return self._client._page(_PATH, dict(params), Network)

    def iterate(self, **params: Unpack[NetworkListParams]) -> Iterator[Network]:
        """Every network, across all pages."""
        yield from self.list(**params)

    def get(self, slug: str | int) -> Response[Network]:
        """``GET /charging-networks/{id|slug}``."""
        return self._client._get(f"{_PATH}/{seg(slug)}", None, Network)

    def pricing(self, slug: str | int) -> Response[NetworkPricing]:
        """``GET /charging-networks/{slug}/pricing``: tariffs only."""
        return self._client._get(f"{_PATH}/{seg(slug)}/pricing", None, NetworkPricing)

    @overload
    def stations(
        self, slug: str | int, *, fields: Literal["summary"], **params: Unpack[StationListParams]
    ) -> Page[StationSummary]: ...
    @overload
    def stations(
        self, slug: str | int, *, fields: Literal["full"] | None = None, **params: Unpack[StationListParams]
    ) -> Page[StationFull]: ...
    @overload
    def stations(
        self, slug: str | int, *, fields: str, **params: Unpack[StationListParams]
    ) -> Page[StationSparse]: ...
    def stations(
        self, slug: str | int, *, fields: str | None = None, **params: Unpack[StationListParams]
    ) -> Page[Any]:
        """``GET /charging-networks/{slug}/stations``: one network's stations.

        Same parameters as ``stations.list()``.
        """
        return self._client._page(
            f"{_PATH}/{seg(slug)}/stations", {**params, "fields": fields}, station_model(fields)
        )


class AsyncNetworks:
    def __init__(self, client: AsyncYonga) -> None:
        self._client = client

    async def list(self, **params: Unpack[NetworkListParams]) -> AsyncPage[Network]:
        """``GET /charging-networks``: list and search operators."""
        return await self._client._page(_PATH, dict(params), Network)

    async def iterate(self, **params: Unpack[NetworkListParams]) -> AsyncIterator[Network]:
        """Every network, across all pages."""
        async for row in await self.list(**params):
            yield row

    async def get(self, slug: str | int) -> Response[Network]:
        """``GET /charging-networks/{id|slug}``."""
        return await self._client._get(f"{_PATH}/{seg(slug)}", None, Network)

    async def pricing(self, slug: str | int) -> Response[NetworkPricing]:
        """``GET /charging-networks/{slug}/pricing``: tariffs only."""
        return await self._client._get(f"{_PATH}/{seg(slug)}/pricing", None, NetworkPricing)

    @overload
    async def stations(
        self, slug: str | int, *, fields: Literal["summary"], **params: Unpack[StationListParams]
    ) -> AsyncPage[StationSummary]: ...
    @overload
    async def stations(
        self, slug: str | int, *, fields: Literal["full"] | None = None, **params: Unpack[StationListParams]
    ) -> AsyncPage[StationFull]: ...
    @overload
    async def stations(
        self, slug: str | int, *, fields: str, **params: Unpack[StationListParams]
    ) -> AsyncPage[StationSparse]: ...
    async def stations(
        self, slug: str | int, *, fields: str | None = None, **params: Unpack[StationListParams]
    ) -> AsyncPage[Any]:
        """``GET /charging-networks/{slug}/stations``: one network's stations."""
        return await self._client._page(
            f"{_PATH}/{seg(slug)}/stations", {**params, "fields": fields}, station_model(fields)
        )
