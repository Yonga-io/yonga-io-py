from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx

import yonga_io.client

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
BASE = "https://dash.yonga.io/api"


def fixture(name: str) -> dict[str, Any]:
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


def to_response(item: str | dict[str, Any] | Exception) -> httpx.Response | Exception:
    if isinstance(item, Exception):
        return item
    f = fixture(item) if isinstance(item, str) else item
    body = f["body"]
    content = body if isinstance(body, str) else json.dumps(body)
    return httpx.Response(f["status"], headers=f["headers"], content=content.encode())


class Seq:
    """Answers every GET with the given fixtures, in order, and records the calls."""

    def __init__(self, router: respx.MockRouter) -> None:
        self._router = router
        self.route: respx.Route | None = None

    def __call__(self, *items: str | dict[str, Any] | Exception) -> respx.Route:
        self.route = self._router.get(url__startswith="https://").mock(
            side_effect=[to_response(i) for i in items]
        )
        return self.route

    @property
    def calls(self) -> list[httpx.Request]:
        assert self.route is not None
        return [c.request for c in self.route.calls]

    def query(self, i: int) -> dict[str, str]:
        return dict(self.calls[i].url.params)

    def paths(self) -> list[str]:
        return [c.url.path for c in self.calls]


@pytest.fixture
def seq() -> Iterator[Seq]:
    with respx.mock(assert_all_called=False) as router:
        yield Seq(router)


@pytest.fixture
def sleeps(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Records retry waits instead of sleeping."""
    waits: list[float] = []

    async def fake_async(seconds: float) -> None:
        waits.append(seconds)

    monkeypatch.setattr(yonga_io.client, "_sleep", waits.append)
    monkeypatch.setattr(yonga_io.client, "_async_sleep", fake_async)
    return waits


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("YONGA_API_TOKEN", "YONGA_API_BASE_URL", "YONGA_TIMEOUT_MS", "YONGA_MAX_RETRIES"):
        monkeypatch.delenv(name, raising=False)
