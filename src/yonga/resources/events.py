"""Changelogs of what was added or deactivated in the last N days. Needs the ``stats:read`` ability."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..models import NetworksChangelog, StationsChangelog
from ..pagination import Response

if TYPE_CHECKING:
    from ..client import AsyncYonga, Yonga


class Events:
    def __init__(self, client: Yonga) -> None:
        self._client = client

    def stations(self, *, days: int | None = None) -> Response[StationsChangelog]:
        """``GET /events/stations-changelog``. Default window: 30 days."""
        return self._client._get("/events/stations-changelog", {"days": days}, StationsChangelog)

    def networks(self, *, days: int | None = None) -> Response[NetworksChangelog]:
        """``GET /events/networks-changelog``. Default window: 30 days."""
        return self._client._get("/events/networks-changelog", {"days": days}, NetworksChangelog)


class AsyncEvents:
    def __init__(self, client: AsyncYonga) -> None:
        self._client = client

    async def stations(self, *, days: int | None = None) -> Response[StationsChangelog]:
        return await self._client._get("/events/stations-changelog", {"days": days}, StationsChangelog)

    async def networks(self, *, days: int | None = None) -> Response[NetworksChangelog]:
        return await self._client._get("/events/networks-changelog", {"days": days}, NetworksChangelog)
