# Impact Observatory

Impact Observatory is a read-only research application for studying how large Hyperliquid perpetual-market trades are associated with subsequent price and liquidity changes. It combines a Python/DuckDB event-study CLI, a Rust/Axum coverage API, and a Next.js research interface. It does not place orders or make causal claims.

![Impact Observatory Overview](docs/screenshots/overview.png)

_Market response overview connected to the local Axum coverage API (`2,919` discovered source files, `1` locally ingested Parquet file)._

## Features

- Discover a pinned snapshot of the [Hydromancer Reservoir](https://huggingface.co/datasets/Hydromancer/hyperliquid-reservoir) dataset without downloading Parquet data.
- Inspect and selectively retrieve individual UTC-day Parquet files with a configurable size ceiling (50 MB default).
- Validate Parquet schemas, row counts, and timestamp coverage locally before analysis.
- Run a local, bounded DuckDB event study on compatible fill and one-minute candle data.
- Query source and local data coverage through a read-only Axum API (`/api/v1/health`, `/api/v1/coverage`, `/api/v1/openapi.json`).
- Review research definitions, data coverage, reproducible run configurations, and methodological limitations in the Next.js web interface.

The current dashboard reports source and local data coverage; it does not yet display event-study results. No empirical study findings are included.

## Interface showcase

| Data Coverage                                                               | Research Lab                                                          |
| --------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| ![Data Coverage](docs/screenshots/data-coverage.png)                        | ![Research Lab](docs/screenshots/research-lab.png)                    |
| _Source inventory vs. locally ingested and schema-validated Parquet files._ | _Reproducible event-study parameter builder with JSON config export._ |

| Methodology                                                                                          |
| ---------------------------------------------------------------------------------------------------- |
| ![Methodology](docs/screenshots/methodology.png)                                                     |
| _In-app research framework covering execution selection, baselines, sampling limits, and inference._ |

## Requirements

- Rust stable
- Python 3.12 and [uv](https://docs.astral.sh/uv/)
- Node.js 24 and [pnpm](https://pnpm.io/)

## Quick start

```bash
make setup
make dev
```

Open <http://localhost:3000>. The development script starts the local Rust API on `127.0.0.1:8787` and the Next.js web application on `127.0.0.1:3000`. Set `IMPACT_API_HOST` or `IMPACT_API_PORT` to change the API bind address; set `IMPACT_API_URL` in the web environment if the API uses a different address.

## CLI workflow

### 1. Discover and plan

Dataset discovery reads remote metadata and does not download Parquet files:

```bash
uv run impact discover --refresh
uv run impact plan --dataset candles_1m --day 2026-11-17
uv run impact plan --dataset fills_perp --venue hyperliquid
```

### 2. Ingest and inspect

Retrieve one selected UTC-day partition (default per-file limit is 50 MB):

```bash
uv run impact ingest --dataset candles_1m --day 2026-11-17
uv run impact inspect data/raw/candles_1m/candles_1m_2026-11-17.parquet
```

Inspect a file plan before retrieval. Fill partitions may exceed the default 50 MB limit; raise `--max-mb` explicitly only after reviewing the source file size. Downloaded data and generated study outputs are stored locally and excluded from Git.

### 3. Run an event study

With compatible local `fills_perp` and `candles_1m` partitions, run a bounded DuckDB study:

```bash
uv run impact analyze --market BTC --min-quote-notional 100000 --overlap-policy isolated
```

The analyzer writes run-scoped CSV and JSON summaries under `data/aggregates/runs/`. Thresholds remain in the source quote currency; the application does not assume that it equals USD.

## Architecture

```text
Hydromancer Reservoir
  → pinned Hugging Face file inventory (data/manifests/source-files.json)
  → selected Parquet files in local data/raw/
  → Python schema inspection and DuckDB event studies (impact_observatory/)
  → run-scoped CSV/JSON summaries (data/aggregates/runs/)
  → Axum health and coverage API (crates/api/)
  → Next.js research interface (apps/web/)
```

The API currently serves health, source/local coverage, and OpenAPI metadata. Study summaries are not yet exposed through the API or displayed in the interface.

## Research principles

- Returns use continuously compounded log changes from an eligible pre-event baseline.
- Direction-adjusted responses describe movement in the aggressor's direction.
- A candle close is used only after its interval has completed.
- Missing and stale observations remain missing; the pipeline does not interpolate them.
- Minute order-book snapshots cannot establish sub-minute liquidity changes.
- Event studies describe observed associations and do not prove causation.
- Stablecoin and HIP-3 quote values are not assumed to equal USD.

## Development & testing

```bash
make setup    # Sync Python dependencies (uv) and web dependencies (pnpm)
make discover # Refresh Hugging Face file inventory
make plan     # Print a retrieval plan for fills_perp
make dev      # Build and run impact-api + Next.js dev server
make test     # Run Cargo workspace tests and pytest suite
make lint     # Run cargo fmt --check and ESLint
make build    # Build the Next.js production bundle
```

See [Contributing](CONTRIBUTING.md), [the roadmap](docs/ROADMAP.md), [the methodology](docs/METHODOLOGY.md), and [the limitations](docs/LIMITATIONS.md).

## Data source and attribution

The upstream [Hydromancer Reservoir dataset](https://huggingface.co/datasets/Hydromancer/hyperliquid-reservoir) is published under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Its current pinned snapshot covers 18 November 2025 through 17 November 2026. Source data is not included in this repository. Review the dataset's attribution and license terms before redistributing source-derived material.

Attribution: Hydromancer, _Hyperliquid Market Data: One Year of Trades, Order Books, Liquidations and Positions_, CC BY 4.0.

## License & Custom Work

[![Hire me](https://img.shields.io/badge/Open%20to%20work-work%40withrana.com-brightgreen)](mailto:work@withrana.com) [![LinkedIn](https://img.shields.io/badge/LinkedIn-workwithrana-0A66C2?style=flat&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/workwithrana)
[![Upwork](https://img.shields.io/badge/Upwork-Hire%20Me-14A800?style=flat&logo=upwork&logoColor=white)](https://www.upwork.com/freelancers/~01bbcf6edb91a8df5f)
[![Contra](https://img.shields.io/badge/Contra-Hire%20Me-000000?style=flat)](https://contra.com/ranajahanzaib/)

**License:** MIT, see [LICENSE](LICENSE). Free for personal, academic, and commercial use. Dataset terms remain separate and are described above.

**Author:** Rana Jahanzaib

**Need this built for your stack?** Email me what you're working on: work@withrana.com
