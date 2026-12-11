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


def _upper_tr(value: str) -> str:
    """Turkish upper-casing, like JavaScript's ``toLocaleUpperCase("tr")``: i → İ, ı → I."""
    return value.replace("i", "İ").replace("ı", "I").upper()


def epdk_match(rows: list[StationSparse], wanted: str) -> int | None:
    """The id of the row whose EPDK id equals ``wanted`` after Turkish upper-casing."""
    key = _upper_tr(wanted.strip())
    for row in rows:
        if row.station_epdk_id is not None and _upper_tr(row.station_epdk_id) == key and row.id is not None:
            return row.id
    return None
