from __future__ import annotations

from typing import Any

import pytest

from tests.conftest import fixture
from yonga_io import parse_rate_limit, speed_bucket, to_bool, to_coordinates
from yonga_io.models import RateLimit, StationSummary


def test_coordinates_from_station_strings() -> None:
    assert to_coordinates({"latitude": "41.03619400", "longitude": "28.98627800"}) == (41.036194, 28.986278)


def test_coordinates_from_model() -> None:
    row = StationSummary.model_validate(fixture("stations/nearby")["body"]["data"][0])
    c = to_coordinates(row)
    assert c is not None and isinstance(c.latitude, float)


def test_coordinates_from_geo_row() -> None:
    assert to_coordinates({"coordinates": {"lat": 39.9, "lng": 32.8}}) == (39.9, 32.8)


def test_coordinates_comma_decimals() -> None:
    assert to_coordinates({"latitude": "39,9387", "longitude": "32,85"}) == (39.9387, 32.85)


def test_coordinates_missing() -> None:
    assert to_coordinates({"latitude": None, "longitude": "28.9"}) is None
    assert to_coordinates({"latitude": "", "longitude": ""}) is None


def test_to_bool() -> None:
    assert to_bool("true") is True
    assert to_bool("false") is False
    assert to_bool(True) is True
    assert to_bool(None) is None
    assert to_bool("yes") is None


@pytest.mark.parametrize(
    ("kw", "bucket"),
    [
        (350, "ultra_fast"),
        (200, "ultra_fast"),
        (199, "very_fast"),
        (100, "very_fast"),
        (99, "fast"),
        (23, "fast"),
        (22, "slow"),
        (3, "slow"),
        (2, None),
        ("150", "very_fast"),
        (None, None),
    ],
)
def test_speed_bucket(kw: Any, bucket: str | None) -> None:
    assert speed_bucket(kw) == bucket


def test_parse_rate_limit() -> None:
    assert parse_rate_limit({"X-RateLimit-Limit": "60", "X-RateLimit-Remaining": "12"}) == RateLimit(
        limit=60, remaining=12
    )
    assert parse_rate_limit({}) is None
