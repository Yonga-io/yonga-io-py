"""The ``Yonga`` (sync) and ``AsyncYonga`` clients."""

from __future__ import annotations

import asyncio
import os
import random
import sys
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import cache
from typing import Any, TypeVar

import httpx
from pydantic import TypeAdapter, ValidationError

from ._version import __version__
from .errors import (
    YongaAPIError,
    YongaConfigError,
    YongaConnectionError,
    YongaError,
    YongaRateLimitError,
    YongaResponseError,
    YongaServerError,
    YongaTimeoutError,
    error_from_response,
    missing_token_message,
)
from .models import Status
from .normalize import parse_rate_limit
from .pagination import AsyncPage, Page, Response
from .resources.events import AsyncEvents, Events
from .resources.geo import AsyncGeo, Geo
from .resources.networks import AsyncNetworks, Networks
from .resources.stations import AsyncStations, Stations

T = TypeVar("T")

DEFAULT_BASE_URL = "https://dash.yonga.io/api"
DEFAULT_TIMEOUT_MS = 15_000
DEFAULT_MAX_RETRIES = 2
MAX_RETRY_DELAY_S = 60.0
"""A ``Retry-After`` longer than this is not waited out; the error is raised instead."""

QueryValue = str | int | float | bool | None
Query = Mapping[str, Any]
DebugOption = bool | Callable[[str], None] | None


@cache
def _adapter(tp: Any) -> TypeAdapter[Any]:
    return TypeAdapter(tp)


def _validate(tp: Any, data: Any) -> Any:
    try:
        return _adapter(tp).validate_python(data)
    except ValidationError as err:
        raise YongaResponseError(
            f"The API returned a response this client can't parse: {err.error_count()} problem(s), "
            f"first: {err.errors()[0]['msg'] if err.errors() else 'unknown'}",
            body=data,
        ) from err


def _env_int(name: str) -> int | None:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return None
    try:
        n = int(raw)
    except ValueError:
        return None
    return n if n >= 0 else None


def _build_params(query: Query | None) -> dict[str, str]:
    params: dict[str, str] = {}
    for key, value in (query or {}).items():
        if value is None:
            continue
        if isinstance(value, bool):
            params[key] = "true" if value else "false"
        else:
            params[key] = str(value)
    return params


def _backoff(attempt: int) -> float:
    base = min(8.0, 0.5 * 2**attempt)
    return base / 2 + random.random() * (base / 2)


def _retry_wait(err: YongaAPIError, attempt: int, max_retries: int) -> float | None:
    """Seconds to wait before retrying, or None to raise now."""
    if attempt >= max_retries:
        return None
    if isinstance(err, YongaRateLimitError):
        wait = err.retry_after if err.retry_after is not None else _backoff(attempt)
        return wait if wait <= MAX_RETRY_DELAY_S else None
    if isinstance(err, YongaServerError):
        return _backoff(attempt)
    return None


def _parse_body(response: httpx.Response) -> Any:
    text = response.text
    if text == "":
        return None
    try:
        return response.json()
    except ValueError:
        return text


@dataclass(frozen=True)
class _Config:
    token: str | None
    base_url: str
    timeout_ms: int
    max_retries: int
    headers: dict[str, str]
    log: Callable[[str], None] | None


def _config(
    token: str | None,
    base_url: str | None,
    timeout_ms: int | None,
    max_retries: int | None,
    headers: Mapping[str, str] | None,
    debug: DebugOption,
) -> _Config:
    env_token = os.environ.get("YONGA_API_TOKEN", "").strip() or None
    env_retries = _env_int("YONGA_MAX_RETRIES")
    log: Callable[[str], None] | None = None
    if debug is True:
        log = _stderr_log
    elif callable(debug):
        log = debug
    return _Config(
        token=token if token is not None else env_token,
        base_url=(base_url or os.environ.get("YONGA_API_BASE_URL") or DEFAULT_BASE_URL).rstrip("/"),
        # 0 would time out every request, so 0 means "use the default", as in yonga-js.
        timeout_ms=timeout_ms or _env_int("YONGA_TIMEOUT_MS") or DEFAULT_TIMEOUT_MS,
        max_retries=max_retries
        if max_retries is not None
        else (env_retries if env_retries is not None else DEFAULT_MAX_RETRIES),
        headers=dict(headers or {}),
        log=log,
    )


def _stderr_log(line: str) -> None:
    print(line, file=sys.stderr)


class _Base:
    _cfg: _Config

    @property
    def base_url(self) -> str:
        return self._cfg.base_url

    @property
    def timeout_ms(self) -> int:
        return self._cfg.timeout_ms

    @property
    def max_retries(self) -> int:
        return self._cfg.max_retries

    def _prepare(
        self, path: str, query: Query | None, auth: bool
    ) -> tuple[str, dict[str, str], dict[str, str]]:
        if auth and not self._cfg.token:
            raise YongaConfigError(missing_token_message())
        headers = {
            "Accept": "application/json",
            "User-Agent": f"yonga-py/{__version__}",
            **self._cfg.headers,
        }
        if auth and self._cfg.token:
            headers["Authorization"] = f"Bearer {self._cfg.token}"
        return f"{self._cfg.base_url}{path}", _build_params(query), headers

    def _log(self, url: str, params: dict[str, str], outcome: str, started: float) -> None:
        if self._cfg.log is None:
            return
        qs = str(httpx.QueryParams(params))
        full = f"{url}?{qs}" if qs else url
        self._cfg.log(f"[yonga] GET {full} -> {outcome} ({int((time.monotonic() - started) * 1000)} ms)")

    def _connection_error(self, url: str, exc: Exception) -> YongaConnectionError:
        if isinstance(exc, httpx.TimeoutException):
            err: YongaConnectionError = YongaTimeoutError(
                f"GET {url} timed out after {self._cfg.timeout_ms} ms"
            )
        else:
            err = YongaConnectionError(f"GET {url} failed: {exc}")
        err.__cause__ = exc
        return err

    @staticmethod
    def _result(response: httpx.Response, body: Any) -> Response[Any]:
        rate_limit = parse_rate_limit(response.headers)
        if response.is_success:
            if not isinstance(body, dict):
                raise YongaError(f"GET {response.url}: expected a JSON object, got {type(body).__name__}")
            envelope: dict[str, Any] = body  # type: ignore[assignment]
            if "data" in envelope:
                meta: dict[str, Any] = envelope.get("meta") or {}
                return Response(
                    data=envelope["data"], meta=meta, rate_limit=rate_limit, status=response.status_code
                )
            # /status has no envelope: the whole body is the data.
            return Response(data=envelope, meta={}, rate_limit=rate_limit, status=response.status_code)
        raise error_from_response(response.status_code, body, response.headers, rate_limit)


class Yonga(_Base):
    """Client for the Yonga REST API.

    >>> yonga = Yonga()  # reads YONGA_API_TOKEN
    >>> page = yonga.stations.nearby(latitude=41.0082, longitude=28.9784, radius=3)
    """

    def __init__(
        self,
        token: str | None = None,
        *,
        base_url: str | None = None,
        timeout_ms: int | None = None,
        max_retries: int | None = None,
        headers: Mapping[str, str] | None = None,
        http_client: httpx.Client | None = None,
        debug: DebugOption = None,
    ) -> None:
        """
        Args:
            token: Bearer token. Default: ``YONGA_API_TOKEN``.
            base_url: Default: ``YONGA_API_BASE_URL``, else https://dash.yonga.io/api
            timeout_ms: Per-request timeout. Default: ``YONGA_TIMEOUT_MS``, else 15000.
            max_retries: Retries on 429 rate limits, 5xx and network errors.
                Default: ``YONGA_MAX_RETRIES``, else 2.
            headers: Extra headers on every request.
            http_client: Your own ``httpx.Client`` (proxies, transports, tests). Not closed by ``close()``.
            debug: True prints one line per request to stderr; a callable receives the lines.
                The token is never logged.
        """
        self._cfg = _config(token, base_url, timeout_ms, max_retries, headers, debug)
        self._owns_http = http_client is None
        self._http = http_client or httpx.Client()
        self.stations = Stations(self)
        self.networks = Networks(self)
        self.geo = Geo(self)
        self.events = Events(self)

    def status(self) -> Status:
        """``GET /status``: public health check. Needs no token and does not count against the quota."""
        return _validate(Status, self.request("/status", auth=False).data)

    def request(self, path: str, query: Query | None = None, *, auth: bool = True) -> Response[Any]:
        """Sends a GET request and returns the parsed envelope with raw ``data``.

        Resources call this; use it directly for endpoints this library does not wrap yet.
        """
        url, params, headers = self._prepare(path, query, auth)
        attempt = 0
        while True:
            started = time.monotonic()
            try:
                response = self._http.get(
                    url, params=params, headers=headers, timeout=self._cfg.timeout_ms / 1000
                )
            except httpx.TransportError as exc:
                err = self._connection_error(url, exc)
                self._log(url, params, type(err).__name__, started)
                if attempt < self._cfg.max_retries:
                    _sleep(_backoff(attempt))
                    attempt += 1
                    continue
                raise err from exc
            self._log(url, params, str(response.status_code), started)
            try:
                return self._result(response, _parse_body(response))
            except YongaAPIError as api_err:
                wait = _retry_wait(api_err, attempt, self._cfg.max_retries)
                if wait is None:
                    raise
                _sleep(wait)
                attempt += 1

    def _get(self, path: str, query: Query | None, tp: Any) -> Response[Any]:
        res = self.request(path, query)
        res.data = _validate(tp, res.data)
        return res

    def _page(self, path: str, query: Query | None, item_type: Any) -> Page[Any]:
        base = dict(query or {})
        res = self.request(path, base)

        def fetch(page: int) -> Page[Any]:
            return self._page(path, {**base, "page": page}, item_type)

        return Page(
            data=_validate(list[item_type], res.data),  # type: ignore[valid-type]
            meta=res.meta,
            rate_limit=res.rate_limit,
            status=res.status,
            _fetch_page=fetch,
        )

    def close(self) -> None:
        if self._owns_http:
            self._http.close()

    def __enter__(self) -> Yonga:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


class AsyncYonga(_Base):
    """Async client for the Yonga REST API. Same methods as :class:`Yonga`, awaited.

    >>> async with AsyncYonga() as yonga:
    ...     page = await yonga.stations.nearby(latitude=41.0082, longitude=28.9784)
    """

    def __init__(
        self,
        token: str | None = None,
        *,
        base_url: str | None = None,
        timeout_ms: int | None = None,
        max_retries: int | None = None,
        headers: Mapping[str, str] | None = None,
        http_client: httpx.AsyncClient | None = None,
        debug: DebugOption = None,
    ) -> None:
        self._cfg = _config(token, base_url, timeout_ms, max_retries, headers, debug)
        self._owns_http = http_client is None
        self._http = http_client or httpx.AsyncClient()
        self.stations = AsyncStations(self)
        self.networks = AsyncNetworks(self)
        self.geo = AsyncGeo(self)
        self.events = AsyncEvents(self)

    async def status(self) -> Status:
        """``GET /status``: public health check. Needs no token and does not count against the quota."""
        return _validate(Status, (await self.request("/status", auth=False)).data)

    async def request(self, path: str, query: Query | None = None, *, auth: bool = True) -> Response[Any]:
        """Sends a GET request and returns the parsed envelope with raw ``data``."""
        url, params, headers = self._prepare(path, query, auth)
        attempt = 0
        while True:
            started = time.monotonic()
            try:
                response = await self._http.get(
                    url, params=params, headers=headers, timeout=self._cfg.timeout_ms / 1000
                )
            except httpx.TransportError as exc:
                err = self._connection_error(url, exc)
                self._log(url, params, type(err).__name__, started)
                if attempt < self._cfg.max_retries:
                    await _async_sleep(_backoff(attempt))
                    attempt += 1
                    continue
                raise err from exc
            self._log(url, params, str(response.status_code), started)
            try:
                return self._result(response, _parse_body(response))
            except YongaAPIError as api_err:
                wait = _retry_wait(api_err, attempt, self._cfg.max_retries)
                if wait is None:
                    raise
                await _async_sleep(wait)
                attempt += 1

    async def _get(self, path: str, query: Query | None, tp: Any) -> Response[Any]:
        res = await self.request(path, query)
        res.data = _validate(tp, res.data)
        return res

    async def _page(self, path: str, query: Query | None, item_type: Any) -> AsyncPage[Any]:
        base = dict(query or {})
        res = await self.request(path, base)

        async def fetch(page: int) -> AsyncPage[Any]:
            return await self._page(path, {**base, "page": page}, item_type)

        return AsyncPage(
            data=_validate(list[item_type], res.data),  # type: ignore[valid-type]
            meta=res.meta,
            rate_limit=res.rate_limit,
            status=res.status,
            _fetch_page=fetch,
        )

    async def aclose(self) -> None:
        if self._owns_http:
            await self._http.aclose()

    async def __aenter__(self) -> AsyncYonga:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()


# Indirections so tests can skip real waiting.
def _sleep(seconds: float) -> None:
    time.sleep(seconds)


async def _async_sleep(seconds: float) -> None:
    await asyncio.sleep(seconds)
