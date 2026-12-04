# Architecture

The current monorepo has a Next.js interface, a Python command-line package for source discovery, bounded retrieval, schema inspection and local event studies, plus Rust calculation and Axum API crates. Axum exposes health, coverage and OpenAPI endpoints. A Next.js request-time route proxies coverage to the local API; the UI shows current source/local file counts. `data/manifests/` stores source and ingestion metadata; `data/raw/` stores selected local source files and is ignored by Git. Event studies write run-ID-addressed CSV and JSON summaries beneath ignored `data/aggregates/runs/`.

The canonical Rust ingestion/normalization and Parquet/DuckDB store remain future work. The current local analyzer uses DuckDB directly over explicitly downloaded source Parquet and writes descriptive summaries. The API does not yet serve those summaries; the UI does not yet render analytical data.
