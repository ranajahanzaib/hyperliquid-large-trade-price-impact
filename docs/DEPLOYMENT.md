# Deployment

Run `make build` from the repository root to create the web production build. The application does not require exchange credentials or a live market connection. The current API exposes health and coverage metadata only; it does not expose research results or data-download operations. Any public deployment that adds downloads or research jobs should include explicit resource limits and access controls.

## Environment and configuration

- Copy `.env.example` to `.env` to override default local bindings, ports, or bounded research limits.
- See `config/research.example.toml` for an example bounded ingestion and local analysis configuration.

## Containerized execution

Dockerfiles for each service live under `infrastructure/`:

- `infrastructure/api.Dockerfile` — builds and runs the Rust Axum API (`impact-api`) on port `8787`.
- `infrastructure/web.Dockerfile` — builds and serves the Next.js frontend on port `3000`.
- `infrastructure/research.Dockerfile` — packages the `impact` Python CLI (`impact_observatory`) with `uv`.

Start the read-only API and web interface locally (bound to `127.0.0.1`):

```bash
docker compose up --build
```

Run bounded CLI commands (such as `plan`, `ingest`, or `analyze`) using the `research` profile without automatically downloading historical archives:

```bash
docker compose --profile research run --rm research plan --dataset fills_perp --venue hyperliquid
```
