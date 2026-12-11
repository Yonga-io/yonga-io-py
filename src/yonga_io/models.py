"""Response models for the Yonga REST API (v1.1.x).

Written by hand against the recorded responses in ``fixtures/``. Values keep the
API's own types: station coordinates are strings and booleans are the strings
``"true"`` / ``"false"``. Use the helpers in :mod:`yonga_io.normalize` to convert them.

Every model allows extra fields, so a field the API adds later is kept
(``model.model_extra``) instead of being dropped.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

BoolString = Literal["true", "false"]
ActiveStatus = Literal["active", "inactive"]
WebStatus = Literal["published", "draft", "review"]


class YongaModel(BaseModel):
    model_config = ConfigDict(extra="allow", frozen=False, populate_by_name=True)


class NamedRef(YongaModel):
    name: str
    slug: str


class LatLng(YongaModel):
    lat: float
    lng: float


class Bounds(YongaModel):
    northeast: LatLng
    southwest: LatLng


class SocketsSummary(YongaModel):
    """Socket counts by power: ultra_fast ≥ 200 kW, very_fast 100–199, fast 23–99, slow 3–22."""

    total: int
    ultra_fast: int
    very_fast: int
    fast: int
    slow: int


# ── Stations ──────────────────────────────────────────────────────────────────


class DistrictRef(YongaModel):
    id: int | None = None
    name: str
    slug: str | None = None


class StationSummary(YongaModel):
    """A station row with ``fields=summary``, and the default for ``stations.nearby()``."""

    id: int
    name: str
    slug: str
    latitude: str | None = None
    """Decimal degrees as a string, e.g. ``"41.03619400"``."""
    longitude: str | None = None
    distance: float | None = None
    """Kilometres from the query point; None unless latitude/longitude were sent."""
    network: NamedRef | None = None
    city: NamedRef | None = None
    district: DistrictRef | None = None
    is_green_station: BoolString
    yonga_url: str | None = None
    map_url: str | None = None
    sockets_summary: SocketsSummary


class Socket(YongaModel):
    id: int
    socket_number: str
    socket_type: Literal["AC", "DC"]
    socket_standard: str
    """e.g. ``"DC_CCS"``, ``"AC_TYPE2"``."""
    power_kw: float
    status: str
    """Registry status. Not live occupancy."""
    web_status: str | None = None
    error_message: str | None = None
    created_at: str
    updated_at: str


class StationNetwork(YongaModel):
    id: int
    name: str
    slug: str
    company_name: str | None = None
    phone: str | None = None
    email: str | None = None
    website_url: str | None = None


class StationCity(YongaModel):
    id: int
    name: str
    slug: str
    plaka: str | None = None
    tkgm_id: str | None = None
    osm_relation_id: str | None = None
    latitude: float | None = None
    longitude: float | None = None


class MahalleRef(YongaModel):
    id: int
    name: str


class StationFull(YongaModel):
    """A full station: the default list row (``fields=full``) and the detail response."""

    id: int
    station_epdk_id: str
    """EPDK registry id, e.g. ``"ŞRJ/18971"``."""
    epdk_id: str
    name: str
    slug: str
    network: StationNetwork | None = None
    city: StationCity | None = None
    district: DistrictRef | None = None
    mahalle: MahalleRef | None = None
    address: str | None = None
    latitude: str | None = None
    longitude: str | None = None
    coordinates: LatLng | None = None
    """Detail response only."""
    google_place_id: str | None = None
    phone: str | None = None
    email: str | None = None
    service_type: Literal["public", "private"]
    is_public: BoolString | None = None
    """Deprecated by the API: read ``service_type``."""
    is_green_station: BoolString
    notes: str | None = None
    station_status: ActiveStatus
    web_status: WebStatus | None = None
    """Detail response only."""
    yonga_url: str | None = None
    map_url: str | None = None
    error_message: str | None = None
    sockets: list[Socket]
    distance: float | None = None
    created_at: str
    updated_at: str


class StationSparse(YongaModel):
    """A row from a sparse ``fields`` list: only the named fields are set."""

    id: int | None = None
    name: str | None = None
    slug: str | None = None
    station_epdk_id: str | None = None
    latitude: str | None = None
    longitude: str | None = None
    distance: float | None = None
    network: NamedRef | None = None
    city: NamedRef | None = None
    district: DistrictRef | None = None
    is_green_station: BoolString | None = None
    yonga_url: str | None = None
    map_url: str | None = None
    sockets_summary: SocketsSummary | None = None
    sockets: list[Socket] | None = None


class MapPin(YongaModel):
    """``GET /charging-stations/map``: one map pin. Public-access stations only."""

    id: int
    slug: str
    name: str
    latitude: str | None = None
    longitude: str | None = None
    network: NamedRef | None = None
    sockets_summary: SocketsSummary


class StationSlug(YongaModel):
    """``GET /charging-stations/slugs``: one station page."""

    slug: str
    city_slug: str
    network_slug: str | None = None
    yonga_path: str
    yonga_url: str
    created_at: str
    updated_at: str


class GroupNetwork(YongaModel):
    id: int
    name: str
    slug: str
    yonga_url: str | None = None


class NetworkStationCount(YongaModel):
    """``group_by=network``: one row per operator."""

    network: GroupNetwork
    station_count: int


# ── Networks ──────────────────────────────────────────────────────────────────


class Network(YongaModel):
    id: int
    name: str
    slug: str
    company_name: str | None = None
    description: str | None = None
    type: str | None = None
    network_status: ActiveStatus
    phone: str | None = None
    email: str | None = None
    logo_url: str | None = None
    linkedin_url: str | None = None
    website_url: str | None = None
    yonga_url: str | None = None
    pricing_url: str | None = None
    app_url_ios: str | None = None
    app_url_android: str | None = None
    app_url_huawei: str | None = None
    address_street: str | None = None
    fiyat_ac: str | None = None
    """AC tariff as a string, e.g. ``"10.99"`` (TRY per kWh)."""
    fiyat_dc_fast: str | None = None
    fiyat_dc_ultra_fast: str | None = None
    fiyat_desc: str | None = None
    """Tariff note, ending with the date it was last checked."""
    data_status: str | None = None
    error_message: str | None = None
    total_stations: int
    total_sockets: int
    total_ac_sockets: int
    total_dc_sockets: int
    total_power_kw: float
    created_at: str
    updated_at: str
    published_at: str | None = None


class NetworkPricing(YongaModel):
    id: int
    name: str
    slug: str
    yonga_url: str | None = None
    fiyat_ac: str | None = None
    fiyat_dc_fast: str | None = None
    fiyat_dc_ultra_fast: str | None = None
    fiyat_desc: str | None = None
    hasPrices: bool


# ── Geography ─────────────────────────────────────────────────────────────────

Polygon = dict[str, Any] | list[Any] | None
"""GeoJSON geometry, or a bare coordinate array on some mahalle rows. Only with ``populate=polygon``."""


class TopNetworkRef(YongaModel):
    id: int
    name: str
    slug: str


class TopNetwork(YongaModel):
    network: TopNetworkRef
    station_count: int


class City(YongaModel):
    id: int
    name: str
    slug: str
    plaka_id: str
    tkgm_id: int | str | None = None
    osm_relation_id: int | str | None = None
    coordinates: LatLng | None = None
    bounds: Bounds | None = None
    polygon: Polygon = None
    created_at: str | None = None
    updated_at: str | None = None


class District(YongaModel):
    id: int
    tkgm_id: int | str | None = None
    name: str
    slug: str
    coordinates: LatLng | None = None
    polygon: Polygon = None


class CityDetail(City):
    districts: list[District] | None = None
    total_stations: int
    total_networks: int
    total_ac_sockets: int
    total_dc_sockets: int
    total_power_kw: float
    top_networks: list[TopNetwork]


class Region(YongaModel):
    id: int
    name: str
    slug: str
    cities_count: int | None = None
    coordinates: LatLng | None = None
    bounds: Bounds | None = None
    cities: list[City] | None = None


class RegionDetail(Region):
    polygon: Polygon = None
    total_stations: int
    total_networks: int
    total_ac_sockets: int
    total_dc_sockets: int
    total_power_kw: float
    top_networks: list[TopNetwork]


class Neighborhood(YongaModel):
    id: int
    name: str
    mahalle_name: str
    slug: str
    tkgm_id: str | None = None
    osm_relation_id: str | None = None
    polygon: Polygon = None


# ── Events ────────────────────────────────────────────────────────────────────


class StationChange(YongaModel):
    id: int
    station_epdk_id: str
    name: str
    slug: str
    network_name: str | None = None
    network_slug: str | None = None
    created_at: str
    updated_at: str


class StationsChangelog(YongaModel):
    added_stations: list[StationChange]
    removed_stations: list[StationChange]


class NetworkChange(YongaModel):
    id: int
    name: str
    slug: str
    company_name: str | None = None
    type: str | None = None
    network_status: ActiveStatus | None = None
    created_at: str
    updated_at: str


class NetworksChangelog(YongaModel):
    added_networks: list[NetworkChange]
    removed_networks: list[NetworkChange]


# ── Envelope ──────────────────────────────────────────────────────────────────


class Pagination(YongaModel):
    page: int
    limit: int
    total_pages: int
    total_results: int


class Status(YongaModel):
    status: int
    message: str
    version: str
    timestamp: str


class RateLimit(YongaModel):
    """``X-RateLimit-Limit`` / ``X-RateLimit-Remaining``. Quota usage is not sent in headers."""

    limit: int
    remaining: int
