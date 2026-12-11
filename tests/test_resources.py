from __future__ import annotations

import copy
from typing import Any

import pytest

from tests.conftest import Seq, fixture
from yonga_io import AsyncYonga, Yonga, YongaNotFoundError
from yonga_io.models import StationFull, StationSparse, StationSummary


def client() -> Yonga:
    return Yonga("t", max_retries=0)


def paged(n: int, total_pages: int = 2) -> dict[str, Any]:
    f = copy.deepcopy(fixture("stations/list-sparse"))
    f["body"]["meta"]["pagination"] = {"page": n, "limit": 2, "total_pages": total_pages, "total_results": 4}
    return f


class TestStations:
    def test_list_full(self, seq: Seq) -> None:
        seq("stations/list-full")
        page = client().stations.list(city="ankara", limit=2)
        assert seq.paths() == ["/api/charging-stations"]
        assert seq.query(0) == {"city": "ankara", "limit": "2"}
        s = page.data[0]
        assert isinstance(s, StationFull)
        assert s.sockets[0].socket_type in ("AC", "DC")
        assert isinstance(s.latitude, str)  # raw value kept
        assert page.pagination is not None and page.pagination.total_results > 0

    def test_list_summary(self, seq: Seq) -> None:
        seq("stations/list-summary")
        page = client().stations.list(city="ankara", limit=2, fields="summary")
        assert isinstance(page.data[0], StationSummary)
        assert page.data[0].sockets_summary.total >= 0
        assert page.data[0].is_green_station in ("true", "false")

    def test_list_sparse(self, seq: Seq) -> None:
        seq("stations/list-sparse")
        page = client().stations.list(fields="id,name,sockets_summary")
        row = page.data[0]
        assert isinstance(row, StationSparse)
        assert row.model_dump(exclude_unset=True).keys() == {"id", "name", "sockets_summary"}

    def test_nearby_defaults_to_summary(self, seq: Seq) -> None:
        seq("stations/nearby")
        page = client().stations.nearby(latitude=41.0369, longitude=28.985, radius=3, socket_type="DC")
        assert seq.query(0) == {
            "fields": "summary",
            "latitude": "41.0369",
            "longitude": "28.985",
            "radius": "3",
            "socket_type": "DC",
        }
        assert isinstance(page.data[0].distance, float)
        assert page.data[0].sockets_summary.total >= 0

    def test_nearby_fields_override(self, seq: Seq) -> None:
        seq("stations/list-full")
        client().stations.nearby(latitude=1, longitude=2, fields="full")
        assert seq.query(0)["fields"] == "full"

    def test_get_by_slug(self, seq: Seq) -> None:
        seq("stations/get")
        res = client().stations.get("corumbel-dc")
        assert seq.paths() == ["/api/charging-stations/corumbel-dc"]
        assert res.data.slug == "corumbel-dc"
        assert len(res.data.sockets) > 0

    def test_get_by_epdk_id_with_slash(self, seq: Seq) -> None:
        seq("stations/search-epdk", "stations/get")
        res = client().stations.get("ŞRJ/18971")
        assert seq.query(0)["search_term"] == "ŞRJ/18971"
        assert seq.query(0)["fields"] == "id,station_epdk_id"
        station_id = fixture("stations/search-epdk")["body"]["data"][0]["id"]
        assert seq.calls[1].url.path == f"/api/charging-stations/{station_id}"
        assert res.data.station_epdk_id == "ŞRJ/18971"

    def test_get_by_epdk_id_matches_case_insensitively(self, seq: Seq) -> None:
        seq("stations/search-epdk", "stations/get")
        res = client().stations.get("şrj/18971")
        assert res.data.station_epdk_id == "ŞRJ/18971"

    def test_nearby_keeps_summary_when_fields_is_none(self, seq: Seq) -> None:
        seq("stations/nearby")
        client().stations.nearby(latitude=1, longitude=2, fields=None)
        assert seq.query(0)["fields"] == "summary"

    def test_get_epdk_not_found(self, seq: Seq) -> None:
        seq("stations/search-epdk")
        with pytest.raises(YongaNotFoundError):
            client().stations.get("ŞRJ/99999999")

    def test_get_encodes_path(self, seq: Seq) -> None:
        seq("stations/get")
        client().stations.get("a b")
        assert seq.calls[0].url.raw_path == b"/api/charging-stations/a%20b"

    def test_map(self, seq: Seq) -> None:
        seq("stations/map")
        res = client().stations.map(city="bilecik")
        assert seq.paths() == ["/api/charging-stations/map"]
        assert seq.query(0) == {"city": "bilecik"}
        assert res.meta["total"] == len(res.data)

    def test_slugs(self, seq: Seq) -> None:
        seq("stations/slugs")
        res = client().stations.slugs(city="bilecik", web_status="draft")
        assert res.data[0].yonga_path.startswith("sarj-istasyonlari/")

    def test_group_by_network(self, seq: Seq) -> None:
        seq("stations/group-by-network")
        res = client().stations.group_by_network(city="bilecik")
        assert seq.query(0) == {"city": "bilecik", "group_by": "network"}
        assert res.meta["group_by"] == "network"
        assert res.data[0].station_count > 0

    def test_iterate_walks_pages(self, seq: Seq) -> None:
        seq(paged(1), paged(2))
        rows = list(client().stations.iterate(fields="id,name", limit=2))
        assert len(rows) == 4
        assert [seq.query(i).get("page") for i in range(2)] == [None, "2"]

    def test_iterate_stops_on_last_page(self, seq: Seq) -> None:
        seq("stations/list-last-page")
        rows = list(client().stations.iterate(city="bilecik", fields="id,name", limit=100))
        assert rows
        assert len(seq.calls) == 1

    def test_next_page(self, seq: Seq) -> None:
        seq(paged(1), paged(2))
        page = client().stations.list(fields="id,name", limit=2)
        assert page.has_next_page()
        nxt = page.next_page()
        assert nxt is not None and not nxt.has_next_page()
        assert nxt.next_page() is None


class TestNetworks:
    def test_paths_and_models(self, seq: Seq) -> None:
        seq("networks/list", "networks/get", "networks/pricing", "networks/stations")
        y = client()
        networks = y.networks.list(limit=2)
        zes = y.networks.get("zes")
        pricing = y.networks.pricing("zes")
        stations = y.networks.stations("zes", limit=2, fields="summary")
        assert seq.paths() == [
            "/api/charging-networks",
            "/api/charging-networks/zes",
            "/api/charging-networks/zes/pricing",
            "/api/charging-networks/zes/stations",
        ]
        assert networks.data[0].total_sockets >= 0
        assert networks.data[0].model_extra is not None and "totalSockets" in networks.data[0].model_extra
        assert zes.data.slug == "zes"
        assert isinstance(pricing.data.hasPrices, bool)
        assert stations.data[0].network is not None and stations.data[0].network.slug == "zes"


class TestGeo:
    def test_hierarchy(self, seq: Seq) -> None:
        seq("geo/regions", "geo/region", "geo/cities", "geo/city", "geo/districts", "geo/neighborhoods")
        y = client()
        regions = y.geo.regions()
        marmara = y.geo.region("marmara")
        cities = y.geo.cities(limit=3)
        ankara = y.geo.city("ankara")
        districts = y.geo.districts("ankara", limit=3)
        mahalles = y.geo.neighborhoods("ankara", "cankaya", limit=3)
        assert seq.paths() == [
            "/api/regions",
            "/api/regions/marmara",
            "/api/cities",
            "/api/cities/ankara",
            "/api/cities/ankara/districts",
            "/api/cities/ankara/districts/cankaya",
        ]
        assert len(regions.data) == 7
        assert marmara.data.top_networks
        assert cities.data[0].plaka_id == "01"
        assert ankara.data.total_stations > 0
        assert districts.data[0].coordinates is not None
        assert mahalles.data[0].mahalle_name


class TestEvents:
    def test_changelogs(self, seq: Seq) -> None:
        seq("events/stations", "events/networks")
        y = client()
        stations = y.events.stations(days=7)
        networks = y.events.networks(days=30)
        assert [(c.url.path, c.url.params["days"]) for c in seq.calls] == [
            ("/api/events/stations-changelog", "7"),
            ("/api/events/networks-changelog", "30"),
        ]
        assert stations.meta["added_count"] == len(stations.data.added_stations)
        assert isinstance(networks.data.removed_networks, list)


class TestAsync:
    async def test_resources(self, seq: Seq) -> None:
        seq(
            "stations/nearby",
            "stations/search-epdk",
            "stations/get",
            "stations/map",
            "stations/slugs",
            "stations/group-by-network",
            "networks/get",
            "networks/pricing",
            "networks/stations",
            "geo/city",
            "geo/neighborhoods",
            "events/stations",
        )
        async with AsyncYonga("t", max_retries=0) as y:
            nearby = await y.stations.nearby(latitude=41.0369, longitude=28.985)
            station = await y.stations.get("ŞRJ/18971")
            await y.stations.map(city="bilecik")
            await y.stations.slugs(city="bilecik")
            await y.stations.group_by_network(city="bilecik")
            await y.networks.get("zes")
            await y.networks.pricing("zes")
            await y.networks.stations("zes", fields="summary")
            ankara = await y.geo.city("ankara")
            await y.geo.neighborhoods("ankara", "cankaya")
            events = await y.events.stations(days=7)
        assert isinstance(nearby.data[0], StationSummary)
        assert station.data.station_epdk_id == "ŞRJ/18971"
        assert ankara.data.total_stations > 0
        assert events.meta["days"] == 7
        assert len(seq.calls) == 12

    async def test_iterate_walks_pages(self, seq: Seq) -> None:
        seq(paged(1), paged(2))
        async with AsyncYonga("t") as y:
            rows = [row async for row in y.stations.iterate(fields="id,name", limit=2)]
        assert len(rows) == 4

    async def test_networks_iterate(self, seq: Seq) -> None:
        f = copy.deepcopy(fixture("networks/list"))
        f["body"]["meta"]["pagination"].update({"page": 1, "total_pages": 1})
        seq(f)
        async with AsyncYonga("t") as y:
            rows = [n async for n in y.networks.iterate(limit=2)]
        assert len(rows) == 2
        assert len(seq.calls) == 1
