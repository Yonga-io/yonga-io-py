"""Helpers that turn the API's raw values into plain Python values.

Responses are never rewritten: call these where you need numbers or booleans.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any, Literal, NamedTuple

from .models import RateLimit

SpeedBucket = Literal["ultra_fast", "very_fast", "fast", "slow"]


class Coordinates(NamedTuple):
    latitude: float
    longitude: float


def _to_number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value) if math.isfinite(value) else None
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        n = float(value.strip().replace(",", "."))
    except ValueError:
        return None
    return n if math.isfinite(n) else None


def _get(row: Any, key: str) -> Any:
    if isinstance(row, Mapping):
        return row.get(key)  # type: ignore[union-attr]
    return getattr(row, key, None)


def to_coordinates(row: Any) -> Coordinates | None:
    """Reads a row's coordinates as floats.

    Works on station rows (string ``latitude``/``longitude``) and geo rows
    (``coordinates: {lat, lng}``), as models or as dicts. Returns None when either
    value is missing or not a number.
    """
    lat = _get(row, "latitude")
    lng = _get(row, "longitude")
    coords = _get(row, "coordinates")
    if lat is None and coords is not None:
        lat = _get(coords, "lat")
    if lng is None and coords is not None:
        lng = _get(coords, "lng")
    latitude = _to_number(lat)
    longitude = _to_number(lng)
    if latitude is None or longitude is None:
        return None
    return Coordinates(latitude, longitude)


def to_bool(value: Any) -> bool | None:
    """``"true"`` → True, ``"false"`` → False. Real booleans pass through; anything else is None."""
    if isinstance(value, bool):
        return value
    if value in ("true", "1", 1):
        return True
    if value in ("false", "0", 0):
        return False
    return None


def speed_bucket(power_kw: Any) -> SpeedBucket | None:
    """The speed bucket a socket's power falls in, as used by ``sockets_summary``.

    ultra_fast ≥ 200 kW, very_fast 100–199, fast 23–99, slow 3–22. None below 3 kW
    or for a non-number.
    """
    kw = _to_number(power_kw)
    if kw is None or kw < 3:
        return None
    if kw >= 200:
        return "ultra_fast"
    if kw >= 100:
        return "very_fast"
    if kw >= 23:
        return "fast"
    return "slow"


def parse_rate_limit(headers: Mapping[str, str]) -> RateLimit | None:
    """Reads ``X-RateLimit-Limit`` / ``X-RateLimit-Remaining``. None when the response has neither."""
    lower = {k.lower(): v for k, v in headers.items()}
    limit = _to_number(lower.get("x-ratelimit-limit"))
    remaining = _to_number(lower.get("x-ratelimit-remaining"))
    if limit is None or remaining is None:
        return None
    return RateLimit(limit=int(limit), remaining=int(remaining))
