# yonga-py

Typed Python client for the [Yonga.io](https://yonga.io) REST API: Turkey's 16,000+ EV charging stations, 180+ charging networks, and its provinces, districts and neighbourhoods.

- Sync (`Yonga`) and async (`AsyncYonga`) clients on `httpx`
- Pydantic v2 models for every response, with editor completion for every parameter
- Pagination with plain `for` / `async for`
- Typed errors, and automatic retries on rate limits using `Retry-After`
- Python 3.10+

## 1. Install

```sh
pip install yonga-py
```

The package installs as `yonga-py` and imports as `yonga_io`. (PyPI `yonga` is an unrelated project with its own `yonga` module, so this one uses a different name. `import yonga_io as yonga` gives you the shorter name.)

## 2. Get a token

1. Create a free account at [dash.yonga.io/register](https://dash.yonga.io/register?utm_source=github&utm_medium=oss&utm_campaign=yonga-io-py) and confirm your email.
2. Sign in at [dash.yonga.io](https://dash.yonga.io). On the home page, under **API Anahtarlarım** (your API keys, [dash.yonga.io/#api-anahtarlari](https://dash.yonga.io/#api-anahtarlari)), create a token.
3. `export YONGA_API_TOKEN="your-token"`

The same token works for the REST API and the [Yonga MCP server](https://github.com/Yonga-io/yonga-io-mcp-quickstart).

## 3. Quick start

```python
from yonga_io import Yonga

yonga = Yonga()  # reads YONGA_API_TOKEN
page = yonga.stations.nearby(latitude=41.0082, longitude=28.9784, radius=3, socket_type="DC")
for s in page.data:
    print(s.name, s.distance, s.sockets_summary.total)
```

Async:

```python
from yonga_io import AsyncYonga

async with AsyncYonga() as yonga:
    page = await yonga.stations.nearby(latitude=41.0082, longitude=28.9784, radius=3)
```

## 4. Resources

### Stations

```python
# Search and filter. Rows are full by default; fields="summary" or a sparse list makes them smaller.
page = yonga.stations.list(city="ankara", connector_type="CCS2", power_min=150, fields="summary")
print(page.pagination.total_results)

# One station by id, slug or EPDK id, with every socket
station = yonga.stations.get("ŞRJ/18971").data

# Station counts per operator, in one request
operators = yonga.stations.group_by_network(city="izmir").data

# Every map pin of a city (unpaginated, public-access stations only)
pins = yonga.stations.map(city="bilecik").data

# Stations that have a page on yonga.io
pages = yonga.stations.slugs(city="bilecik").data
```

`stations.nearby()` defaults to `fields="summary"`; `stations.list()` keeps the API default, `full`.

An EPDK id with a slash, such as `ŞRJ/18971`, can't go in a REST path, so `stations.get()` looks it up with a search first: that takes two requests.

### Networks

```python
networks = yonga.networks.list(search_term="sarj").data  # accent-insensitive
zes = yonga.networks.get("zes").data
tariffs = yonga.networks.pricing("zes").data  # fiyat_ac, fiyat_dc_fast, fiyat_dc_ultra_fast, fiyat_desc
zes_stations = yonga.networks.stations("zes", city="ankara", fields="summary")
```

### Geography

```python
regions = yonga.geo.regions().data  # 7 bölge
cities = yonga.geo.cities(limit=100).data  # 81 il
ankara = yonga.geo.city("ankara").data  # totals and top_networks
districts = yonga.geo.districts("ankara").data  # ilçe
mahalles = yonga.geo.neighborhoods("ankara", "cankaya").data  # mahalle
outline = yonga.geo.city("izmir", populate="polygon").data.polygon  # simplified GeoJSON
```

### Events

```python
res = yonga.events.stations(days=7)  # res.data.added_stations, res.data.removed_stations
yonga.events.networks(days=30)
```

The changelogs need the `stats:read` ability on your token.

### Status

```python
yonga.status()  # Status(status=200, message=..., version="1.1.8", timestamp=...). No token needed.
```

## 5. Pagination

List methods return a `Page` (or `AsyncPage`). It has `data`, `meta`, `pagination` and `rate_limit`, and it can fetch the next page:

```python
page = yonga.stations.list(city="bursa", limit=100, fields="summary")
while page:
    print(len(page.data))
    page = page.next_page()  # None after the last page

# Or let the library walk the pages: one request per page
for s in yonga.stations.iterate(city="bursa", limit=100, fields="summary"):
    print(s.name)

# Async
async for s in async_yonga.stations.iterate(city="bursa", limit=100, fields="summary"):
    print(s.name)
```

`page.data` is the rows of one page. Iterating `page` itself walks every page after it too.

Paging costs one request per page against your quota. For counts, read `page.pagination.total_results` or use `group_by_network()`.

## 6. Errors and retries

Every error extends `YongaError`. API errors extend `YongaAPIError` and carry `status`, `code` (the API's `error.name`), `message`, `details`, `body` and `rate_limit`.

| Class | When |
|---|---|
| `YongaConfigError` | No token. Raised before any request, with a link to register |
| `YongaAuthError` | 401: token missing, revoked or unknown |
| `YongaForbiddenError` | 403: the token lacks the ability, or the account lacks API access |
| `YongaNotFoundError` | 404: unknown slug, id or route |
| `YongaValidationError` | 422: bad parameter; `details` maps each field to its messages |
| `YongaRateLimitError` | 429 rate limit; `retry_after` in seconds |
| `YongaQuotaExceededError` | 429 monthly quota spent; `resets_at`, `quota`, `used` |
| `YongaServerError` | 5xx |
| `YongaConnectionError`, `YongaTimeoutError` | No response, or slower than `timeout_ms` |
| `YongaResponseError` | The API answered with a shape this client can't parse; `body` holds the raw data |

Rate limits (429 `TooManyRequestsError`, and the edge limit in front of the API), 5xx and network errors are retried up to `max_retries` times. A 429 waits for `Retry-After`; everything else backs off exponentially. A spent quota is never retried, and neither is a `Retry-After` longer than a minute.

```python
from yonga_io import YongaNotFoundError, YongaQuotaExceededError

try:
    yonga.networks.get("neva")
except YongaNotFoundError:
    print([n.slug for n in yonga.networks.list(search_term="neva").data])  # ['neva-sarj']
except YongaQuotaExceededError as err:
    print("Quota renews at", err.resets_at)
```

## 7. Configuration

```python
Yonga(
    "…",  # token; default: YONGA_API_TOKEN
    base_url="https://dash.yonga.io/api",  # default: YONGA_API_BASE_URL
    timeout_ms=15_000,  # default: YONGA_TIMEOUT_MS; 0 means the default
    max_retries=2,  # default: YONGA_MAX_RETRIES
    http_client=httpx.Client(proxy="…"),  # your own httpx client
    headers={"X-Request-Id": "…"},
    debug=True,  # one line per request to stderr; never logs the token
)
```

Debug lines include the full query string, so in a bot or app they contain your users' coordinates. Keep `debug` off in production, or pass a function that drops them.

Use `with Yonga() as yonga:` (or `async with AsyncYonga()`) to close the connection pool when you're done.

## 8. Models and raw values

Responses keep the API's own values, so what you read matches the [API docs](https://yonga.io/docs/):

- Station `latitude` / `longitude` are strings such as `"41.03619400"`.
- `is_green_station` and `is_public` are the strings `"true"` / `"false"`.

Helpers convert them where you need to:

```python
from yonga_io import speed_bucket, to_bool, to_coordinates

to_coordinates(station)  # Coordinates(latitude=41.036194, longitude=28.986278) or None
to_bool(station.is_green_station)  # True / False / None
speed_bucket(socket.power_kw)  # "ultra_fast" | "very_fast" | "fast" | "slow" | None
# ultra_fast ≥ 200 kW, very_fast 100–199, fast 23–99, slow 3–22
```

Models are in `yonga_io.models` (`StationSummary`, `StationFull`, `Socket`, `Network`, `CityDetail`, …). They keep fields the API adds later in `model.model_extra`, and `model.model_dump()` gives you a plain dict, for example for a pandas DataFrame (see [examples/to_dataframe.py](examples/to_dataframe.py)).

A socket's `status` is the registry state, not live availability. Data comes from the EPDK registry and is updated daily.

`yonga.request(path, query)` calls any endpoint this library doesn't wrap yet and returns a `Response` with the raw `data`.

## 9. Limits

Quota and rate limits are per account and shared by every token, the REST API and the MCP server. Every response's `rate_limit` shows the current window. Plans: [yonga.io/platform/fiyatlandirma](https://yonga.io/platform/fiyatlandirma/).

## 10. Using an AI assistant instead

To ask questions in Claude, Cursor or VS Code rather than write code, connect the Yonga MCP server: [yonga-io-mcp-quickstart](https://github.com/Yonga-io/yonga-io-mcp-quickstart).

The JavaScript/TypeScript client with the same methods: [yonga-io-js](https://github.com/Yonga-io/yonga-io-js).

## 11. License and contributing

MIT. See [LICENSE](LICENSE) and [CHANGELOG.md](CHANGELOG.md).

```sh
uv sync
uv run pytest          # unit tests against recorded fixtures, no token needed
uv run ruff check .
uv run pyright
```

`fixtures/` is a copy of the recorded API responses in yonga-js. Update it with `./scripts/sync-fixtures.sh`. The parity checklist lives in [yonga-io-js/PARITY.md](https://github.com/Yonga-io/yonga-io-js/blob/master/PARITY.md).

Supported API version: 1.1.x (`yonga.status()` reports it).
