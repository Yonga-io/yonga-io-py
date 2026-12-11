"""Turkey's geography: regions (bölge) → cities (il) → districts (ilçe) → neighbourhoods (mahalle)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from typing_extensions import Unpack

from ..models import City, CityDetail, District, Neighborhood, Region, RegionDetail
from ..pagination import AsyncPage, Page, Response
from ..params import GeoListParams, PolygonParams
from ._util import seg

if TYPE_CHECKING:
    from ..client import AsyncYonga, Yonga


class Geo:
    def __init__(self, client: Yonga) -> None:
        self._client = client

    def regions(self, **params: Unpack[GeoListParams]) -> Page[Region]:
        """``GET /regions``: the 7 regions."""
        return self._client._page("/regions", dict(params), Region)

    def region(self, slug: str | int, **params: Unpack[PolygonParams]) -> Response[RegionDetail]:
        """``GET /regions/{slug}``: one region with charging totals and ``top_networks``."""
        return self._client._get(f"/regions/{seg(slug)}", dict(params), RegionDetail)

    def cities(self, **params: Unpack[GeoListParams]) -> Page[City]:
        """``GET /cities``: the 81 cities (il)."""
        return self._client._page("/cities", dict(params), City)

    def city(self, slug: str | int, **params: Unpack[PolygonParams]) -> Response[CityDetail]:
        """``GET /cities/{slug|plaka|tkgm_id|id}``: one city with charging totals and ``top_networks``."""
        return self._client._get(f"/cities/{seg(slug)}", dict(params), CityDetail)

    def districts(self, city: str | int, **params: Unpack[GeoListParams]) -> Page[District]:
        """``GET /cities/{city}/districts``: a city's districts (ilçe)."""
        return self._client._page(f"/cities/{seg(city)}/districts", dict(params), District)

    def neighborhoods(
        self, city: str | int, district: str | int, **params: Unpack[GeoListParams]
    ) -> Page[Neighborhood]:
        """``GET /cities/{city}/districts/{district}``: a district's neighbourhoods (mahalle)."""
        return self._client._page(
            f"/cities/{seg(city)}/districts/{seg(district)}", dict(params), Neighborhood
        )


class AsyncGeo:
    def __init__(self, client: AsyncYonga) -> None:
        self._client = client

    async def regions(self, **params: Unpack[GeoListParams]) -> AsyncPage[Region]:
        return await self._client._page("/regions", dict(params), Region)

    async def region(self, slug: str | int, **params: Unpack[PolygonParams]) -> Response[RegionDetail]:
        return await self._client._get(f"/regions/{seg(slug)}", dict(params), RegionDetail)

    async def cities(self, **params: Unpack[GeoListParams]) -> AsyncPage[City]:
        return await self._client._page("/cities", dict(params), City)

    async def city(self, slug: str | int, **params: Unpack[PolygonParams]) -> Response[CityDetail]:
        return await self._client._get(f"/cities/{seg(slug)}", dict(params), CityDetail)

    async def districts(self, city: str | int, **params: Unpack[GeoListParams]) -> AsyncPage[District]:
        return await self._client._page(f"/cities/{seg(city)}/districts", dict(params), District)

    async def neighborhoods(
        self, city: str | int, district: str | int, **params: Unpack[GeoListParams]
    ) -> AsyncPage[Neighborhood]:
        return await self._client._page(
            f"/cities/{seg(city)}/districts/{seg(district)}", dict(params), Neighborhood
        )
