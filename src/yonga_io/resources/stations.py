from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from typing import TYPE_CHECKING, Any, Literal, overload

from typing_extensions import Unpack

from ..errors import YongaNotFoundError
from ..models import (
    MapPin,
    NetworkStationCount,
    StationFull,
    StationSlug,
    StationSparse,
    StationSummary,
)
from ..pagination import AsyncPage, Page, Response
from ..params import GroupByParams, NearbyParams, StationListParams
from ._util import epdk_match, seg, station_model

if TYPE_CHECKING:
    from ..client import AsyncYonga, Yonga

WebStatus = Literal["published", "draft", "review"]
_PATH = "/charging-stations"


def _not_found(id_or_slug: str, res: Response[Any]) -> YongaNotFoundError:
    return YongaNotFoundError(
        "Charging station not found",
        status=404,
        code="NotFoundError",
        details={"slug": id_or_slug},
        rate_limit=res.rate_limit,
    )


def _epdk_query(id_or_slug: str) -> dict[str, Any]:
    return {"search_term": id_or_slug, "fields": "id,station_epdk_id", "limit": 10}


class Stations:
    def __init__(self, client: Yonga) -> None:
        self._client = client

    @overload
    def list(
        self, *, fields: Literal["summary"], **params: Unpack[StationListParams]
    ) -> Page[StationSummary]: ...
    @overload
    def list(
        self, *, fields: Literal["full"] | None = None, **params: Unpack[StationListParams]
    ) -> Page[StationFull]: ...
    @overload
    def list(self, *, fields: str, **params: Unpack[StationListParams]) -> Page[StationSparse]: ...
    def list(self, *, fields: str | None = None, **params: Unpack[StationListParams]) -> Page[Any]:
        """``GET /charging-stations``: search and filter stations.

        Rows are full by default (``fields=full``); pass ``fields="summary"`` for slim
        rows or a sparse list such as ``"id,name,sockets_summary"``.
        """
        return self._client._page(_PATH, {**params, "fields": fields}, station_model(fields))

    @overload
    def nearby(
        self,
        *,
        latitude: float,
        longitude: float,
        fields: Literal["summary"] | None = "summary",
        **params: Unpack[NearbyParams],
    ) -> Page[StationSummary]: ...
    @overload
    def nearby(
        self, *, latitude: float, longitude: float, fields: Literal["full"], **params: Unpack[NearbyParams]
    ) -> Page[StationFull]: ...
    @overload
    def nearby(
        self, *, latitude: float, longitude: float, fields: str, **params: Unpack[NearbyParams]
    ) -> Page[StationSparse]: ...
    def nearby(
        self,
        *,
        latitude: float,
        longitude: float,
        fields: str | None = "summary",
        **params: Unpack[NearbyParams],
    ) -> Page[Any]:
        """Stations near a point, nearest first, with ``distance`` in km.

        Unlike ``list()``, rows default to ``fields="summary"``. ``radius`` is in km (default 10, max 200).
        """
        fields = fields or "summary"
        query = {**params, "latitude": latitude, "longitude": longitude, "fields": fields}
        return self._client._page(_PATH, query, station_model(fields))

    @overload
    def iterate(
        self, *, fields: Literal["summary"], **params: Unpack[StationListParams]
    ) -> Iterator[StationSummary]: ...
    @overload
    def iterate(
        self, *, fields: Literal["full"] | None = None, **params: Unpack[StationListParams]
    ) -> Iterator[StationFull]: ...
    @overload
    def iterate(self, *, fields: str, **params: Unpack[StationListParams]) -> Iterator[StationSparse]: ...
    def iterate(self, *, fields: str | None = None, **params: Unpack[StationListParams]) -> Iterator[Any]:
        """Every row of a listing, across all pages. One request per page.

        Prefer ``page.pagination.total_results`` or ``group_by_network()`` when you only need counts.
        """
        yield from self._client._page(_PATH, {**params, "fields": fields}, station_model(fields))

    def get(self, id_or_slug: str | int) -> Response[StationFull]:
        """``GET /charging-stations/{id|slug|EPDK id}``: one station with every socket.

        The REST route cannot take an EPDK id that contains a slash (e.g. ``ŞRJ/18971``),
        so such ids are resolved with a ``search_term`` lookup first: two requests.
        """
        key: str | int = id_or_slug
        if isinstance(id_or_slug, str) and "/" in id_or_slug:
            hits: Page[StationSparse] = self._client._page(_PATH, _epdk_query(id_or_slug), StationSparse)
            match = epdk_match(hits.data, id_or_slug)
            if match is None:
                raise _not_found(id_or_slug, hits)
            key = match
        return self._client._get(f"{_PATH}/{seg(key)}", None, StationFull)

    def map(self, *, city: str, network: str | None = None) -> Response[list[MapPin]]:
        """``GET /charging-stations/map``: every map pin of one city, unpaginated.

        Public-access stations only.
        """
        return self._client._get(f"{_PATH}/map", {"city": city, "network": network}, list[MapPin])

    def slugs(
        self, *, city: str | None = None, web_status: WebStatus | None = None
    ) -> Response[list[StationSlug]]:
        """``GET /charging-stations/slugs``: stations with a page on yonga.io.

        Default ``web_status=published``.
        """
        return self._client._get(
            f"{_PATH}/slugs", {"city": city, "web_status": web_status}, list[StationSlug]
        )

    def group_by_network(self, **params: Unpack[GroupByParams]) -> Response[list[NetworkStationCount]]:
        """``group_by=network``: station counts per operator for the same filters, in one request."""
        return self._client._get(_PATH, {**params, "group_by": "network"}, list[NetworkStationCount])


class AsyncStations:
    def __init__(self, client: AsyncYonga) -> None:
        self._client = client

    @overload
    async def list(
        self, *, fields: Literal["summary"], **params: Unpack[StationListParams]
    ) -> AsyncPage[StationSummary]: ...
    @overload
    async def list(
        self, *, fields: Literal["full"] | None = None, **params: Unpack[StationListParams]
    ) -> AsyncPage[StationFull]: ...
    @overload
    async def list(self, *, fields: str, **params: Unpack[StationListParams]) -> AsyncPage[StationSparse]: ...
    async def list(self, *, fields: str | None = None, **params: Unpack[StationListParams]) -> AsyncPage[Any]:
        """``GET /charging-stations``: search and filter stations. See :meth:`Stations.list`."""
        return await self._client._page(_PATH, {**params, "fields": fields}, station_model(fields))

    @overload
    async def nearby(
        self,
        *,
        latitude: float,
        longitude: float,
        fields: Literal["summary"] | None = "summary",
        **params: Unpack[NearbyParams],
    ) -> AsyncPage[StationSummary]: ...
    @overload
    async def nearby(
        self, *, latitude: float, longitude: float, fields: Literal["full"], **params: Unpack[NearbyParams]
    ) -> AsyncPage[StationFull]: ...
    @overload
    async def nearby(
        self, *, latitude: float, longitude: float, fields: str, **params: Unpack[NearbyParams]
    ) -> AsyncPage[StationSparse]: ...
    async def nearby(
        self,
        *,
        latitude: float,
        longitude: float,
        fields: str | None = "summary",
        **params: Unpack[NearbyParams],
    ) -> AsyncPage[Any]:
        """Stations near a point, nearest first. Rows default to ``fields="summary"``."""
        fields = fields or "summary"
        query = {**params, "latitude": latitude, "longitude": longitude, "fields": fields}
        return await self._client._page(_PATH, query, station_model(fields))

    @overload
    def iterate(
        self, *, fields: Literal["summary"], **params: Unpack[StationListParams]
    ) -> AsyncIterator[StationSummary]: ...
    @overload
    def iterate(
        self, *, fields: Literal["full"] | None = None, **params: Unpack[StationListParams]
    ) -> AsyncIterator[StationFull]: ...
    @overload
    def iterate(
        self, *, fields: str, **params: Unpack[StationListParams]
    ) -> AsyncIterator[StationSparse]: ...
    async def iterate(
        self, *, fields: str | None = None, **params: Unpack[StationListParams]
    ) -> AsyncIterator[Any]:
        """Every row of a listing, across all pages. ``async for s in yonga.stations.iterate(...)``."""
        page = await self._client._page(_PATH, {**params, "fields": fields}, station_model(fields))
        async for row in page:
            yield row

    async def get(self, id_or_slug: str | int) -> Response[StationFull]:
        """One station by id, slug or EPDK id. See :meth:`Stations.get`."""
        key: str | int = id_or_slug
        if isinstance(id_or_slug, str) and "/" in id_or_slug:
            hits: AsyncPage[StationSparse] = await self._client._page(
                _PATH, _epdk_query(id_or_slug), StationSparse
            )
            match = epdk_match(hits.data, id_or_slug)
            if match is None:
                raise _not_found(id_or_slug, hits)
            key = match
        return await self._client._get(f"{_PATH}/{seg(key)}", None, StationFull)

    async def map(self, *, city: str, network: str | None = None) -> Response[list[MapPin]]:
        """``GET /charging-stations/map``: every map pin of one city, unpaginated."""
        return await self._client._get(f"{_PATH}/map", {"city": city, "network": network}, list[MapPin])

    async def slugs(
        self, *, city: str | None = None, web_status: WebStatus | None = None
    ) -> Response[list[StationSlug]]:
        """``GET /charging-stations/slugs``: stations with a page on yonga.io."""
        return await self._client._get(
            f"{_PATH}/slugs", {"city": city, "web_status": web_status}, list[StationSlug]
        )

    async def group_by_network(self, **params: Unpack[GroupByParams]) -> Response[list[NetworkStationCount]]:
        """``group_by=network``: station counts per operator, in one request."""
        return await self._client._get(_PATH, {**params, "group_by": "network"}, list[NetworkStationCount])
