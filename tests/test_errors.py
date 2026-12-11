from __future__ import annotations

import httpx
import pytest

from tests.conftest import Seq, fixture
from yonga_io import (
    AsyncYonga,
    Yonga,
    YongaAPIError,
    YongaAuthError,
    YongaConnectionError,
    YongaForbiddenError,
    YongaNotFoundError,
    YongaQuotaExceededError,
    YongaRateLimitError,
    YongaServerError,
    YongaTimeoutError,
    YongaValidationError,
)

CASES = [
    ("errors/401-missing-token", YongaAuthError, 401, None),
    ("errors/403-forbidden", YongaForbiddenError, 403, "ForbiddenError"),
    ("errors/404-station", YongaNotFoundError, 404, "NotFoundError"),
    ("errors/404-route", YongaNotFoundError, 404, None),
    ("errors/422-limit", YongaValidationError, 422, "ValidationError"),
    ("errors/429-quota", YongaQuotaExceededError, 429, "QuotaExceededError"),
    ("errors/429-rate-limit", YongaRateLimitError, 429, "TooManyRequestsError"),
    ("errors/429-cloudflare", YongaRateLimitError, 429, "rate_limited"),
    ("errors/500-server", YongaServerError, 500, "InternalServerError"),
]


@pytest.mark.parametrize(("name", "cls", "status", "code"), CASES)
def test_error_mapping(seq: Seq, name: str, cls: type[YongaAPIError], status: int, code: str | None) -> None:
    seq(name)
    with pytest.raises(cls) as info:
        Yonga("t", max_retries=0).stations.list()
    err = info.value
    assert isinstance(err, YongaAPIError)
    assert err.status == status
    assert err.code == code
    assert err.name == cls.__name__
    assert err.message


def test_401_explains_where_to_get_a_token(seq: Seq) -> None:
    seq("errors/401-missing-token")
    with pytest.raises(YongaAuthError) as info:
        Yonga("t").stations.list()
    assert "Valid Access token is Required" in str(info.value)
    assert "dash.yonga.io" in str(info.value)


def test_422_details(seq: Seq) -> None:
    seq("errors/422-limit")
    with pytest.raises(YongaValidationError) as info:
        Yonga("t").stations.list(limit=500)
    assert list(info.value.details) == ["limit"]


def test_quota_fields(seq: Seq) -> None:
    seq("errors/429-quota")
    with pytest.raises(YongaQuotaExceededError) as info:
        Yonga("t").stations.list()
    assert info.value.resets_at == "2026-12-17T09:00:00Z"
    assert info.value.quota == 25000
    assert info.value.used == 25000


def test_rate_limit_retry_after_from_header(seq: Seq) -> None:
    seq("errors/429-rate-limit")
    with pytest.raises(YongaRateLimitError) as info:
        Yonga("t", max_retries=0).stations.list()
    assert info.value.retry_after == 2


class TestRetries:
    def test_retries_429_after_retry_after(self, seq: Seq, sleeps: list[float]) -> None:
        seq("errors/429-rate-limit", "stations/list-full")
        page = Yonga("t", max_retries=2).stations.list()
        assert sleeps == [2]
        assert len(seq.calls) == 2
        assert page.data

    def test_retries_cloudflare_limit(self, seq: Seq, sleeps: list[float]) -> None:
        seq("errors/429-cloudflare", "stations/list-full")
        Yonga("t", max_retries=1).stations.list()
        assert sleeps == [10]

    def test_retries_5xx_with_backoff(self, seq: Seq, sleeps: list[float]) -> None:
        seq("errors/500-server", "errors/500-server", "stations/list-full")
        Yonga("t", max_retries=2).stations.list()
        assert len(sleeps) == 2
        assert 0.25 <= sleeps[0] <= 0.5
        assert 0.5 <= sleeps[1] <= 1.0

    def test_gives_up_after_max_retries(self, seq: Seq, sleeps: list[float]) -> None:
        seq("errors/500-server", "errors/500-server")
        with pytest.raises(YongaServerError):
            Yonga("t", max_retries=1).stations.list()
        assert len(seq.calls) == 2

    def test_never_retries_quota(self, seq: Seq, sleeps: list[float]) -> None:
        seq("errors/429-quota")
        with pytest.raises(YongaQuotaExceededError):
            Yonga("t", max_retries=2).stations.list()
        assert len(seq.calls) == 1
        assert sleeps == []

    def test_long_retry_after_is_not_waited(self, seq: Seq, sleeps: list[float]) -> None:
        long = fixture("errors/429-rate-limit")
        long["headers"]["retry-after"] = "3600"
        seq(long)
        with pytest.raises(YongaRateLimitError) as info:
            Yonga("t", max_retries=2).stations.list()
        assert info.value.retry_after == 3600
        assert sleeps == []

    @pytest.mark.parametrize(
        "name", ["errors/401-missing-token", "errors/403-forbidden", "errors/404-station", "errors/422-limit"]
    )
    def test_never_retries_other_4xx(self, seq: Seq, sleeps: list[float], name: str) -> None:
        seq(name)
        with pytest.raises(YongaAPIError):
            Yonga("t", max_retries=2).stations.list()
        assert len(seq.calls) == 1

    def test_network_errors_retry_then_raise(self, seq: Seq, sleeps: list[float]) -> None:
        seq(httpx.ConnectError("boom"), httpx.ConnectError("boom"))
        with pytest.raises(YongaConnectionError) as info:
            Yonga("t", max_retries=1).stations.list()
        assert isinstance(info.value.__cause__, httpx.ConnectError)
        assert len(seq.calls) == 2

    def test_timeout(self, seq: Seq, sleeps: list[float]) -> None:
        seq(httpx.ReadTimeout("slow"))
        with pytest.raises(YongaTimeoutError):
            Yonga("t", max_retries=0, timeout_ms=10).stations.list()

    async def test_async_retry(self, seq: Seq, sleeps: list[float]) -> None:
        seq("errors/429-rate-limit", "stations/list-full")
        async with AsyncYonga("t", max_retries=2) as y:
            page = await y.stations.list()
        assert sleeps == [2]
        assert page.data

    async def test_async_quota_not_retried(self, seq: Seq, sleeps: list[float]) -> None:
        seq("errors/429-quota")
        async with AsyncYonga("t", max_retries=2) as y:
            with pytest.raises(YongaQuotaExceededError):
                await y.stations.list()
        assert len(seq.calls) == 1
