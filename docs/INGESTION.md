# Discovery and ingestion

Run `uv run impact discover --refresh` to enumerate the selected Hugging Face snapshot without downloading data. The command records the source revision so a subsequent retrieval resolves against the same snapshot.

Run `uv run impact plan --dataset fills_perp --venue hyperliquid` or provide `--day YYYY-MM-DD` to inspect one file. Retrieve one file only with `uv run impact ingest --dataset DATASET --day YYYY-MM-DD [--venue VENUE] [--max-mb 50]`. `fills_perp` uses the venue directory; candle and order-book layouts are discovered from the snapshot. Dates and dataset names are validated. Files above the per-file ceiling are refused.

The loader checks the selected file for required columns, records row count, row groups, field types, nullability and timestamp bounds, calculates a local SHA-256, and appends the source revision and object identifier to the local `data/manifests/ingestion-runs.jsonl` log. `impact inspect data/raw/...parquet` repeats the Parquet metadata inspection. Retrieval does not normalize the file, register it in DuckDB, or create canonical partitions; a downloaded file is not the same as analyzed coverage.

An event study requires both a compatible fill partition and matching one-minute candles. Fill partitions may exceed the default 50 MB ceiling; inspect them with `impact plan` and increase `--max-mb` only after reviewing the file size.
