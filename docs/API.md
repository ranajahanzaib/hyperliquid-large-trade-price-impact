# API

The local Axum service binds to `127.0.0.1:8787` by default and currently serves:

- `GET /api/v1/health` — process health and API version.
- `GET /api/v1/coverage` — pinned source inventory and local file counts, bytes, and schema-validation count/state by dataset.
- `GET /api/v1/openapi.json` — the current small OpenAPI document.

The Next.js route `/api/v1/coverage` proxies coverage with a short timeout and no-store behavior. The API does not expose events, studies, runs, diagnostics, or exports. These endpoints require bounded validated filters, parameterized queries, query timeouts, and provenance-bearing response metadata.
