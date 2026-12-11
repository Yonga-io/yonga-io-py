# Fixtures

Shared JSON responses for the `yonga-js` and `yonga-py` test suites. This folder is the canonical copy; `yonga-py` syncs it with `scripts/sync-fixtures.sh`.

Each file has the same shape:

```json
{ "recorded": true, "request": { "method": "GET", "path": "…", "query": {}, "auth": true }, "status": 200, "headers": {}, "body": {} }
```

- `"recorded": true` files come from the live API via `scripts/record-fixtures.mjs`. Only rate-limit and content-type headers are kept.
- `"recorded": false` files are written by hand from the documented error shapes (403, 429, 500), because those can't be triggered safely.
- `errors/429-cloudflare.json` is a real response from the Cloudflare rate limit in front of `dash.yonga.io`. Its body is not the Yonga error envelope, which is why it is kept.

Re-record after an API change: `YONGA_API_TOKEN=… npm run fixtures:record` (about 27 requests against your quota).
