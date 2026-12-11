"""Errors raised by the Yonga client. Class names match yonga-js."""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from .models import RateLimit

REGISTER_URL = "https://dash.yonga.io/register?utm_source=github&utm_medium=oss&utm_campaign=yonga-io-py"
DOCS_URL = "https://yonga.io/docs/"
PRICING_URL = "https://yonga.io/platform/fiyatlandirma/"


class YongaError(Exception):
    """Base class of every error this library raises."""

    @property
    def name(self) -> str:
        return type(self).__name__

    @property
    def message(self) -> str:
        return str(self.args[0]) if self.args else ""


class YongaConfigError(YongaError):
    """The client is misconfigured, e.g. no token. Raised before any request is sent."""


class YongaConnectionError(YongaError):
    """The request never got an HTTP response: DNS, TLS, connection reset."""


class YongaTimeoutError(YongaConnectionError):
    """The request took longer than ``timeout_ms``."""


class YongaAPIError(YongaError):
    """The API answered with an error status."""

    status: int
    code: str | None
    """``error.name`` from the API envelope, e.g. ``"NotFoundError"``."""
    details: dict[str, Any]
    body: Any
    """The parsed response body, whatever its shape."""
    rate_limit: RateLimit | None

    def __init__(
        self,
        message: str,
        *,
        status: int,
        code: str | None = None,
        details: Mapping[str, Any] | None = None,
        body: Any = None,
        rate_limit: RateLimit | None = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.details = dict(details or {})
        self.body = body
        self.rate_limit = rate_limit

    def __repr__(self) -> str:
        return f"{self.name}(status={self.status}, code={self.code!r}, message={self.message!r})"


class YongaAuthError(YongaAPIError):
    """401: the token is missing, revoked or unknown."""


class YongaForbiddenError(YongaAPIError):
    """403: the token lacks the route's ability, or the account lacks API/MCP access."""


class YongaNotFoundError(YongaAPIError):
    """404: unknown slug, id or route."""


class YongaValidationError(YongaAPIError):
    """422: a parameter failed validation. ``details`` maps each field to its messages."""


class YongaRateLimitError(YongaAPIError):
    """429 TooManyRequestsError (or the Cloudflare edge limit): wait ``retry_after`` seconds."""

    retry_after: float | None

    def __init__(self, message: str, *, retry_after: float | None = None, **kwargs: Any) -> None:
        super().__init__(message, **kwargs)
        self.retry_after = retry_after


class YongaQuotaExceededError(YongaAPIError):
    """429 QuotaExceededError: the monthly quota is spent. Never retried."""

    resets_at: str | None
    """When the quota renews, as an ISO 8601 string."""
    quota: int | None
    used: int | None

    def __init__(self, message: str, **kwargs: Any) -> None:
        super().__init__(message, **kwargs)
        d = self.details
        self.resets_at = d.get("resets_at") if isinstance(d.get("resets_at"), str) else None
        self.quota = d.get("quota") if isinstance(d.get("quota"), int) else None
        self.used = d.get("used") if isinstance(d.get("used"), int) else None


class YongaServerError(YongaAPIError):
    """5xx: the API failed. Retried up to ``max_retries`` before this is raised."""


class YongaResponseError(YongaError):
    """The API answered, but with a shape this client can't parse (for example after an API change).

    ``body`` holds the raw ``data`` that failed validation. yonga-js has no equivalent: it does not
    validate responses at runtime.
    """

    def __init__(self, message: str, *, body: Any = None) -> None:
        super().__init__(message)
        self.body = body


def missing_token_message(register_url: str = REGISTER_URL) -> str:
    return (
        f"No Yonga API token. Create a free account at {register_url} and set YONGA_API_TOKEN "
        f"(or pass token=...). Docs: {DOCS_URL}"
    )


def _num(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value) if math.isfinite(value) else None
    if isinstance(value, str) and value.strip():
        try:
            n = float(value)
        except ValueError:
            return None
        return n if math.isfinite(n) else None
    return None


def error_from_response(
    status: int,
    body: Any,
    headers: Mapping[str, str],
    rate_limit: RateLimit | None,
) -> YongaAPIError:
    """Builds the right error class from a non-2xx response.

    Handles the ``{data: null, error}`` envelope, the 401 ``{meta: {message, status}}``
    body, the route-fallback ``{message, status}``, and Cloudflare's rate-limit body.
    """
    message = f"HTTP {status}"
    code: str | None = None
    details: dict[str, Any] = {}

    if isinstance(body, dict):
        b: dict[str, Any] = body  # type: ignore[assignment]
        err = b.get("error")
        meta = b.get("meta")
        if isinstance(err, dict):
            e: dict[str, Any] = err  # type: ignore[assignment]
            if isinstance(e.get("message"), str):
                message = e["message"]
            if isinstance(e.get("name"), str):
                code = e["name"]
            if isinstance(e.get("details"), dict):
                details = dict(e["details"])
        elif isinstance(meta, dict) and isinstance(meta.get("message"), str):  # type: ignore[union-attr]
            message = str(meta["message"])  # type: ignore[index]
        elif isinstance(b.get("message"), str):
            message = b["message"]
        elif b.get("cloudflare_error") is True:
            code = b["error_name"] if isinstance(b.get("error_name"), str) else "cloudflare"
            if isinstance(b.get("title"), str):
                message = b["title"]
            if "retry_after" in b:
                details = {"retry_after": b["retry_after"]}
    elif isinstance(body, str) and body.strip():
        message = body.strip()[:200]

    kwargs: dict[str, Any] = {
        "status": status,
        "code": code,
        "details": details,
        "body": body,
        "rate_limit": rate_limit,
    }

    if status == 401:
        return YongaAuthError(
            f"{message}. Check YONGA_API_TOKEN; create a token at https://dash.yonga.io "
            f"(account: {REGISTER_URL}).",
            **kwargs,
        )
    if status == 403:
        return YongaForbiddenError(message, **kwargs)
    if status == 404:
        return YongaNotFoundError(message, **kwargs)
    if status == 422:
        return YongaValidationError(message, **kwargs)
    if status == 429:
        if code == "QuotaExceededError":
            return YongaQuotaExceededError(message, **kwargs)
        retry_after = _num(headers.get("retry-after"))
        if retry_after is None:
            retry_after = _num(details.get("retry_after"))
        return YongaRateLimitError(message, retry_after=retry_after, **kwargs)
    if status >= 500:
        return YongaServerError(message, **kwargs)
    return YongaAPIError(message, **kwargs)
