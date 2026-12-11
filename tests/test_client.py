from __future__ import annotations

import pytest

from tests.conftest import Seq
from yonga_io import AsyncYonga, Yonga, YongaConfigError, YongaError, YongaResponseError
from yonga_io.models import RateLimit


def test_missing_token_fails_at_first_request_with_links(seq: Seq) -> None:
    seq()
    yonga = Yonga()  # constructing without a token is fine
    with pytest.raises(YongaConfigError) as info:
        yonga.stations.list()
    msg = str(info.value)
    assert "https://dash.yonga.io/register" in msg
    assert "YONGA_API_TOKEN" in msg
    assert "https://yonga.io/docs/" in msg
    assert seq.calls == []


def test_status_needs_no_token(seq: Seq) -> None:
    seq("status")
    status = Yonga().status()
    assert status.version.startswith("1.1.")
    assert "authorization" not in seq.calls[0].headers
    assert seq.paths() == ["/api/status"]


def test_reads_environment(seq: Seq, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("YONGA_API_TOKEN", "env-token")
    monkeypatch.setenv("YONGA_API_BASE_URL", "https://dash.example.test/api/")
    monkeypatch.setenv("YONGA_TIMEOUT_MS", "5000")
    monkeypatch.setenv("YONGA_MAX_RETRIES", "0")
    seq("stations/list-full")
    yonga = Yonga()
    assert yonga.timeout_ms == 5000
    assert yonga.max_retries == 0
    yonga.stations.list(limit=2)
    req = seq.calls[0]
    assert (
        f"{req.url.scheme}://{req.url.host}{req.url.path}"
        == "https://dash.example.test/api/charging-stations"
    )
    assert req.headers["authorization"] == "Bearer env-token"


def test_explicit_options_win(seq: Seq, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("YONGA_API_TOKEN", "env-token")
    seq("stations/list-full")
    Yonga("explicit").stations.list()
    assert seq.calls[0].headers["authorization"] == "Bearer explicit"


def test_user_agent_and_custom_headers(seq: Seq) -> None:
    seq("stations/list-full")
    Yonga("t", headers={"X-Trace": "1"}).stations.list()
    assert seq.calls[0].headers["user-agent"].startswith("yonga-py/")
    assert seq.calls[0].headers["x-trace"] == "1"


def test_debug_log_never_contains_token(seq: Seq) -> None:
    lines: list[str] = []
    seq("stations/list-full")
    Yonga("secret-token-123", debug=lines.append).stations.list()
    assert len(lines) == 1
    assert "GET https://dash.yonga.io/api/charging-stations -> 200" in lines[0]
    assert "secret-token-123" not in "\n".join(lines)


def test_query_drops_none_and_serialises_booleans(seq: Seq) -> None:
    seq("stations/list-full")
    Yonga("t").stations.list(limit=2, is_green_station=True)
    assert seq.query(0) == {"is_green_station": "true", "limit": "2"}


def test_rate_limit_headers_on_responses(seq: Seq) -> None:
    seq("stations/list-full")
    page = Yonga("t").stations.list()
    assert page.rate_limit == RateLimit(limit=1000, remaining=999)


def test_context_manager_closes_owned_client(seq: Seq) -> None:
    seq("status")
    with Yonga("t") as yonga:
        yonga.status()
    assert yonga._http.is_closed


async def test_async_client_basics(seq: Seq) -> None:
    seq("status", "stations/list-full")
    async with AsyncYonga("t") as yonga:
        status = await yonga.status()
        page = await yonga.stations.list(limit=2)
    assert status.version.startswith("1.1.")
    assert len(page.data) == 2
    assert seq.calls[1].headers["authorization"] == "Bearer t"


async def test_async_missing_token(seq: Seq) -> None:
    seq()
    with pytest.raises(YongaConfigError):
        await AsyncYonga().stations.list()


def test_timeout_of_zero_means_the_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("YONGA_TIMEOUT_MS", "0")
    assert Yonga(token="t").timeout_ms == 15_000
    assert Yonga(token="t", timeout_ms=0).timeout_ms == 15_000


def test_unparseable_response_raises_yonga_response_error(seq: Seq) -> None:
    seq({"status": 200, "headers": {"content-type": "application/json"}, "body": {"data": {"id": "notint"}}})
    with pytest.raises(YongaResponseError) as info:
        Yonga(token="t", max_retries=0).stations.get("x")
    assert isinstance(info.value, YongaError)
    assert info.value.body == {"id": "notint"}
