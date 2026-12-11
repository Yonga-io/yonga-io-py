"""Typed client for the Yonga.io REST API: Turkey's EV charging stations, networks and geography."""

from ._version import __version__
from .client import DEFAULT_BASE_URL, DEFAULT_MAX_RETRIES, DEFAULT_TIMEOUT_MS, AsyncYonga, Yonga
from .errors import (
    YongaAPIError,
    YongaAuthError,
    YongaConfigError,
    YongaConnectionError,
    YongaError,
    YongaForbiddenError,
    YongaNotFoundError,
    YongaQuotaExceededError,
    YongaRateLimitError,
    YongaResponseError,
    YongaServerError,
    YongaTimeoutError,
    YongaValidationError,
)
from .normalize import Coordinates, SpeedBucket, parse_rate_limit, speed_bucket, to_bool, to_coordinates
from .pagination import AsyncPage, Page, Response

__all__ = [
    "DEFAULT_BASE_URL",
    "DEFAULT_MAX_RETRIES",
    "DEFAULT_TIMEOUT_MS",
    "AsyncPage",
    "AsyncYonga",
    "Coordinates",
    "Page",
    "Response",
    "SpeedBucket",
    "Yonga",
    "YongaAPIError",
    "YongaAuthError",
    "YongaConfigError",
    "YongaConnectionError",
    "YongaError",
    "YongaForbiddenError",
    "YongaNotFoundError",
    "YongaQuotaExceededError",
    "YongaRateLimitError",
    "YongaResponseError",
    "YongaServerError",
    "YongaTimeoutError",
    "YongaValidationError",
    "__version__",
    "parse_rate_limit",
    "speed_bucket",
    "to_bool",
    "to_coordinates",
]
