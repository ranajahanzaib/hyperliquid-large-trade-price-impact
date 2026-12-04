# Dataset discovery and source notes

## Source

Primary source: [Hydromancer/hyperliquid-reservoir](https://huggingface.co/datasets/Hydromancer/hyperliquid-reservoir), CC BY 4.0. The Hugging Face snapshot described by the dataset card covers 18 Nov 2025 through 17 Nov 2026. This is a dated snapshot and can differ from Reservoir's requester-pays S3 archive.

The visible dataset card identifies three relevant subsets: `fills_perp`, `candles_1m`, and `orderbooks_perps`. It reports 112,733,388 one-minute candle rows and 149,049,153 order-book snapshots; books begin 15 Dec 2025. These are source-card figures, not local ingestion counts. Source data is not distributed in this repository. A 17 Nov 2026 candle partition was used as a schema-inspection sample; local coverage depends on files retrieved by each user.

`impact discover --refresh` enumerates Parquet paths, file sizes, object identifiers, repository revision, license, and discovery date into `data/manifests/source-files.json`. This establishes the exact file inventory for a pinned snapshot. `impact ingest` enforces a per-file size ceiling, validates required columns, reads the Parquet footer and projected timestamp coverage, hashes the file, and appends provenance to the local `data/manifests/ingestion-runs.jsonl` log. Direct schema inspection has covered one candle partition; Parquet metadata for fills and order-books remains to be inspected.

### Direct inspection: 17 Nov 2026 candle partition

- File: `candles_1m/candles_1m_2026-11-17.parquet`
- Source size: 7,606,853 bytes; 442,517 rows; 3 row groups.
- Timestamp column: `minute`, `timestamp[us, tz=UTC]`, non-null; observed bounds 00:00 through 23:59 UTC.
- Other columns: `coin`, `dex`, `asset_class`, nullable decimal `open`, `high`, `low`, `close`, and `volume`.
- `volume` is `decimal128(38, 10)`; OHLC columns are `decimal128(20, 10)`.
- The example partition's size and temporal coverage describe that sample only, not a complete candles coverage statement.

## Known source semantics

The Hydromancer [schema documentation](https://github.com/genkisudo/hydromancer/blob/main/docs.md) describes fill columns including `coin`, `dex`, `asset_class`, `base_symbol`, `quote_symbol`, `price`, `size`, `side`, UTC `timestamp` (milliseconds in current docs), `direction`, `tx_hash`, `order_id`, `trade_id`, `crossed`, optional TWAP ID, and liquidation fields. Optional fee columns vary by date. The dataset card should be checked against each downloaded Parquet schema before processing.

Ordinary fills appear twice, once per account; the documented `crossed = true` convention retains one record per execution. Side (`buy`/`sell`) describes aggressor trade direction. `direction` describes position changes and is not an aggressor-side field. Liquidations, ADL, TWAP, builder, settlement, and other exceptional rows must not be silently mixed into ordinary market executions.

Candles mark interval opens. A candle close is unavailable until the interval ends. The one-minute bars are appropriate for completed-bar responses, not millisecond price paths. Order-book snapshots are periodic and have bounded displayed levels; they cannot reconstruct order additions, cancellations, queue position, or continuous liquidity evolution.

Quote and collateral currencies differ across markets. `price × size` is quote-denominated notional unless an independently verified conversion exists; it is not automatically USD.

## Retrieval

Discovery itself downloads no data. `impact plan` selects a matching file and prints its source size. `impact ingest` downloads exactly one selected file and refuses files above the configured maximum (50 MB default). The file ceiling can be raised explicitly; inspect the plan first. Files are cached below `data/raw/`, which is Git-ignored.

## Licensing

Dataset attribution: Hydromancer, _Hyperliquid Market Data: One Year of Trades, Order Books, Liquidations and Positions_, CC BY 4.0. Follow the dataset's current license and attribution terms for redistribution and derived data.
