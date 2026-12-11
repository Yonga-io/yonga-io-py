# Changelog

## 0.1.0 (unreleased)

First release. Supports Yonga API 1.1.x.

- `Yonga` and `AsyncYonga` clients: token from `YONGA_API_TOKEN`, timeouts, retries, custom `httpx` client, debug log without the token.
- Stations: `list`, `nearby`, `get` (id, slug or EPDK id), `map`, `slugs`, `group_by_network`, `iterate`.
- Networks: `list`, `get`, `pricing`, `stations`, `iterate`.
- Geo: `regions`, `region`, `cities`, `city`, `districts`, `neighborhoods`.
- Events: `stations`, `networks` changelogs.
- `status()`.
- Imports as `yonga_io` (PyPI `yonga` is an unrelated project).
- `YongaResponseError` when a response can't be parsed, instead of a raw pydantic `ValidationError`.
- `timeout_ms=0` means the default timeout.
- `networks.list(network_status="all")`.
- EPDK ids match with Turkish upper-casing, as in yonga-js.
- `pandas` extra for `examples/to_dataframe.py`.
- Pydantic v2 models for every response.
- Typed errors for 401, 403, 404, 422, both 429s, 5xx, timeouts and connection failures.
- Helpers: `to_coordinates`, `to_bool`, `speed_bucket`, `parse_rate_limit`.
