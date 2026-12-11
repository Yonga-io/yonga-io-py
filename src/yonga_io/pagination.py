"""Response containers and pagination."""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable, Iterator
from dataclasses import dataclass, field
from typing import Any, Generic, TypeVar

from .models import Pagination, RateLimit

T = TypeVar("T")


@dataclass
class Response(Generic[T]):
    """A response from the API: the envelope's ``data`` and ``meta``, plus the rate-limit headers."""

    data: T
    meta: dict[str, Any]
    rate_limit: RateLimit | None
    """``X-RateLimit-Limit`` / ``X-RateLimit-Remaining`` of this response, when sent."""
    status: int


def _pagination(meta: dict[str, Any]) -> Pagination | None:
    raw = meta.get("pagination")
    return Pagination.model_validate(raw) if isinstance(raw, dict) else None


def _has_next(pagination: Pagination | None, rows: int) -> bool:
    return pagination is not None and pagination.page < pagination.total_pages and rows > 0


@dataclass
class Page(Response[list[T]]):
    """One page of a listing. ``for row in page`` walks this page and every page after it."""

    _fetch_page: Callable[[int], Page[T]] = field(repr=False, default=None)  # type: ignore[assignment]

    @property
    def pagination(self) -> Pagination | None:
        return _pagination(self.meta)

    def has_next_page(self) -> bool:
        return _has_next(self.pagination, len(self.data))

    def next_page(self) -> Page[T] | None:
        """Fetches the next page, or returns None on the last one."""
        p = self.pagination
        if p is None or not self.has_next_page():
            return None
        return self._fetch_page(p.page + 1)

    def __iter__(self) -> Iterator[T]:  # type: ignore[override]
        """Yields every row from this page onwards, one request per page."""
        page: Page[T] | None = self
        while page is not None:
            yield from page.data
            page = page.next_page()


@dataclass
class AsyncPage(Response[list[T]]):
    """One page of a listing. ``async for row in page`` walks this page and every page after it."""

    _fetch_page: Callable[[int], Awaitable[AsyncPage[T]]] = field(repr=False, default=None)  # type: ignore[assignment]

    @property
    def pagination(self) -> Pagination | None:
        return _pagination(self.meta)

    def has_next_page(self) -> bool:
        return _has_next(self.pagination, len(self.data))

    async def next_page(self) -> AsyncPage[T] | None:
        """Fetches the next page, or returns None on the last one."""
        p = self.pagination
        if p is None or not self.has_next_page():
            return None
        return await self._fetch_page(p.page + 1)

    async def __aiter__(self) -> AsyncIterator[T]:
        """Yields every row from this page onwards, one request per page."""
        page: AsyncPage[T] | None = self
        while page is not None:
            for row in page.data:
                yield row
            page = await page.next_page()
