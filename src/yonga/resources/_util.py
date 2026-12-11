from __future__ import annotations

from typing import Any
from urllib.parse import quote

from ..models import StationFull, StationSparse, StationSummary


def seg(value: str | int) -> str:
    """URL-encodes one path segment."""
    return quote(str(value), safe="")


def station_model(fields: str | None) -> Any:
    if fields is None or fields == "full":
        return StationFull
    if fields == "summary":
        return StationSummary
    return StationSparse


def epdk_match(rows: list[StationSparse], wanted: str) -> int | None:
    """The id of the row whose EPDK id equals ``wanted``, case-insensitively."""
    key = wanted.strip().upper()
    for row in rows:
        if row.station_epdk_id is not None and row.station_epdk_id.upper() == key and row.id is not None:
            return row.id
    return None
