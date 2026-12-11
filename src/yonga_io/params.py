"""Query parameters, as TypedDicts so editors complete them. Names match the API (snake_case)."""

from __future__ import annotations

from typing import Literal

from typing_extensions import TypedDict


class PageParams(TypedDict, total=False):
    page: int
    limit: int
    """Max 100 for stations, networks, regions and cities; 200 for districts and mahalles."""


class StationFilters(TypedDict, total=False):
    city: str
    district: str
    network: str
    connector_type: str
    """``CCS2``, ``Type2`` or ``CHAdeMO``."""
    socket_type: Literal["AC", "DC"]
    power_min: float
    power_max: float
    search_term: str
    """Min 3 characters. Accent-insensitive; every whitespace-separated token must match."""
    service_type: Literal["public", "private"]
    is_green_station: bool
    station_status: Literal["active", "inactive"]
    web_status: Literal["published", "draft", "review"]


class StationListParams(StationFilters, PageParams, total=False):
    latitude: float
    longitude: float
    radius: float
    """Kilometres, 0.1–200, default 10."""


class NearbyParams(StationFilters, PageParams, total=False):
    radius: float
    """Kilometres, 0.1–200, default 10."""


class GroupByParams(StationFilters, total=False):
    latitude: float
    longitude: float
    radius: float


class NetworkListParams(PageParams, total=False):
    search_term: str
    network: str
    network_status: Literal["active", "inactive", "all"]
    type: str
    hasPrices: bool


class PolygonParams(TypedDict, total=False):
    populate: str
    """Comma-separated relations, e.g. ``"polygon"`` or ``"districts,polygon"``."""
    polygon_detail: Literal["simplified", "full"]


class GeoListParams(PageParams, PolygonParams, total=False):
    search: str
