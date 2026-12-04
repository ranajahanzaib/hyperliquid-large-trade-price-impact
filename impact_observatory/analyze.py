"""Local Parquet event study: verified crossed fills against completed 1m candle closes."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Literal

import duckdb
import numpy as np
import pyarrow.parquet as pq

FILL_COLUMNS = {
    "coin", "dex", "asset_class", "quote_symbol", "price", "size", "side", "timestamp",
    "direction", "trade_id", "crossed", "is_liquidation", "twap_id",
}
CANDLE_COLUMNS = {"coin", "dex", "asset_class", "close"}
SPECIAL_DIRECTIONS = (
    "Auto-Deleveraging", "Net Child Vaults", "Settlement", "Spot Dust Conversion",
)


def _parquet_files(root: Path, dataset: str) -> list[Path]:
    return sorted((root / dataset).rglob("*.parquet"))


def _sql_string(value: str) -> str:
    """Quote a local file path discovered under the selected data directory."""
    return "'" + value.replace("'", "''") + "'"


def _validate_schema(paths: list[Path], required: set[str], description: str) -> None:
    if not paths:
        raise ValueError(f"No local {description} Parquet files found")
    for path in paths:
        present = set(pq.read_schema(path).names)
        missing = sorted(required - present)
        if missing:
            raise ValueError(f"Unsupported {description} schema in {path.name}; missing: {', '.join(missing)}")


def _date_bound(value: str | None, end: bool = False) -> datetime | None:
    if value is None:
        return None
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("Dates must use YYYY-MM-DD")
    bound = datetime.combine(parsed, time.min, timezone.utc)
    return bound + timedelta(days=1) if end else bound


def analyze_local(
    data_root: Path,
    output_root: Path,
    *,
    market: str | None = None,
    venue: str | None = None,
    min_quote_notional: float = 100_000,
    from_date: str | None = None,
    to_date: str | None = None,
    horizons_minutes: tuple[int, ...] = (1, 5, 15, 30, 60),
    overlap_policy: Literal["all", "isolated"] = "all",
    contamination_minutes: int = 15,
    max_events: int = 100_000,
    memory_limit: str = "2GB",
) -> dict:
    """Compute descriptive response estimates from explicitly downloaded local files.

    Quote notional remains denominated in the instrument's quote asset. Candle-close
    timestamps are derived from the minute interval boundary and never interpolated.
    """
    if not np.isfinite(min_quote_notional) or min_quote_notional < 0:
        raise ValueError("Minimum quote notional must be finite and nonnegative")
    if not horizons_minutes or any(horizon <= 0 for horizon in horizons_minutes):
        raise ValueError("At least one positive response horizon is required")
    if overlap_policy not in ("all", "isolated"):
        raise ValueError("overlap_policy must be all or isolated")
    if contamination_minutes < 1 or max_events < 1:
        raise ValueError("contamination window and maximum event count must be positive")
    if not re.fullmatch(r"\d+(?:KB|MB|GB|TB)", memory_limit, re.IGNORECASE):
        raise ValueError("memory_limit must be an amount such as 2GB")

    fill_files = _parquet_files(data_root, "fills_perp")
    candle_files = _parquet_files(data_root, "candles_1m")
    _validate_schema(fill_files, FILL_COLUMNS, "perpetual fills")
    _validate_schema(candle_files, CANDLE_COLUMNS, "minute candles")
    candle_time_columns: set[str] = set()
    for path in candle_files:
        candidates = set(pq.read_schema(path).names).intersection({"minute", "timestamp"})
        if len(candidates) != 1:
            raise ValueError(f"Unsupported candle timestamp column in {path.name}; expected exactly one of minute or timestamp")
        candle_time_columns.update(candidates)
    if len(candle_time_columns) != 1:
        raise ValueError("Minute candle files use inconsistent or unsupported timestamp columns")
    candle_time = candle_time_columns.pop()
    if candle_time not in {"minute", "timestamp"}:
        raise ValueError("Candle timestamp must be `minute` or `timestamp`")

    start = _date_bound(from_date)
    end = _date_bound(to_date, end=True)
    if start and end and start >= end:
        raise ValueError("from-date must be on or before to-date")

    connection = duckdb.connect(database=":memory:")
    connection.execute(f"SET memory_limit = '{memory_limit.upper()}'")
    connection.execute("SET TimeZone = 'UTC'")
    connection.execute("SET threads = 2")
    fill_list = ", ".join(_sql_string(str(path)) for path in fill_files)
    candle_list = ", ".join(_sql_string(str(path)) for path in candle_files)
    connection.execute(f"CREATE VIEW fills AS SELECT * FROM read_parquet([{fill_list}], union_by_name=true)")
    connection.execute(f"CREATE VIEW candles AS SELECT * FROM read_parquet([{candle_list}], union_by_name=true)")

    conditions = [
        "asset_class = 'perp'", "crossed IS TRUE", "LOWER(CAST(side AS VARCHAR)) IN ('buy', 'sell')",
        "COALESCE(is_liquidation, FALSE) IS FALSE", "twap_id IS NULL",
        "COALESCE(direction, '') NOT IN ('Auto-Deleveraging', 'Net Child Vaults', 'Settlement', 'Spot Dust Conversion')",
        "CAST(price AS DOUBLE) > 0", "CAST(size AS DOUBLE) > 0",
    ]
    parameters: list[object] = []
    if market:
        conditions.append("coin = ?")
        parameters.append(market)
    if venue:
        conditions.append("dex = ?")
        parameters.append(venue)
    if start:
        conditions.append("timestamp >= ?")
        parameters.append(start)
    if end:
        conditions.append("timestamp < ?")
        parameters.append(end)
    where = " AND ".join(conditions)
    parameters.append(min_quote_notional)
    event_query = f"""SELECT CAST(trade_id AS VARCHAR) AS trade_id, CAST(timestamp AS TIMESTAMPTZ) AS event_time,
               coin, dex, quote_symbol, LOWER(CAST(side AS VARCHAR)) AS side,
               CAST(price AS DOUBLE) AS execution_price, CAST(size AS DOUBLE) AS size,
               CAST(price AS DOUBLE) * CAST(size AS DOUBLE) AS quote_notional
        FROM fills WHERE {where}
        QUALIFY ROW_NUMBER() OVER (PARTITION BY dex, coin, trade_id ORDER BY timestamp) = 1
          AND CAST(price AS DOUBLE) * CAST(size AS DOUBLE) >= ?
        ORDER BY timestamp, dex, coin, trade_id
        LIMIT {max_events + 1}"""
    event_result = connection.sql(event_query, params=parameters).to_arrow_table()
    event_count = event_result.num_rows
    if event_count > max_events:
        connection.close()
        raise ValueError(f"More than {max_events:,} qualifying events exceeds --max-events {max_events:,}; narrow the market/date range or raise the explicit limit")
    connection.register("events", event_result)

    contamination_seconds = contamination_minutes * 60
    connection.execute(
        f"""CREATE TEMP TABLE overlap AS
        SELECT trade_id, dex, coin,
               COUNT(*) OVER (PARTITION BY dex, coin ORDER BY EPOCH(event_time)
                 RANGE BETWEEN {contamination_seconds} PRECEDING AND {contamination_seconds} FOLLOWING) AS neighbors
        FROM events"""
    )
    horizon_rows = ", ".join(f"({int(horizon)})" for horizon in sorted(set(horizons_minutes)))
    connection.execute(f"CREATE TEMP TABLE horizons AS SELECT * FROM (VALUES {horizon_rows}) AS values_table(minutes)")
    connection.execute(
        f"""CREATE TEMP TABLE event_responses AS
        SELECT e.trade_id, e.event_time, e.coin, e.dex, e.quote_symbol, e.side,
               e.execution_price, e.size, e.quote_notional, h.minutes AS horizon_minutes,
               b.price AS baseline_price, b.observed_at AS baseline_at,
               o.price AS observed_price, o.observed_at AS observed_at,
               date_diff('millisecond', e.event_time, o.observed_at) / 1000.0 AS effective_horizon_seconds,
               CASE WHEN b.price > 0 AND o.price > 0 THEN 10000 * LN(o.price / b.price) END AS raw_response_bps,
               CASE WHEN b.price > 0 AND o.price > 0
                    THEN (CASE WHEN e.side = 'buy' THEN 1 ELSE -1 END) * 10000 * LN(o.price / b.price) END AS direction_adjusted_bps,
               CASE WHEN b.price > 0 THEN (CASE WHEN e.side = 'buy' THEN 1 ELSE -1 END) * 10000 * LN(e.execution_price / b.price) END AS execution_displacement_bps,
               COALESCE(x.neighbors, 1) AS events_in_contamination_window
        FROM events e
        CROSS JOIN horizons h
        LEFT JOIN overlap x ON x.trade_id = e.trade_id AND x.coin = e.coin AND x.dex = e.dex
        LEFT JOIN LATERAL (
          SELECT CAST(c.close AS DOUBLE) AS price, c.{candle_time} + INTERVAL '1 minute' AS observed_at
          FROM candles c WHERE c.coin = e.coin AND c.dex = e.dex AND c.asset_class = 'perp'
            AND c.{candle_time} + INTERVAL '1 minute' <= e.event_time
            AND c.{candle_time} + INTERVAL '1 minute' >= e.event_time - INTERVAL '90 seconds'
            AND CAST(c.close AS DOUBLE) > 0
          ORDER BY c.{candle_time} DESC LIMIT 1
        ) b ON TRUE
        LEFT JOIN LATERAL (
          SELECT CAST(c.close AS DOUBLE) AS price, c.{candle_time} + INTERVAL '1 minute' AS observed_at
          FROM candles c WHERE c.coin = e.coin AND c.dex = e.dex AND c.asset_class = 'perp'
            AND c.{candle_time} + INTERVAL '1 minute' > e.event_time
            AND c.{candle_time} + INTERVAL '1 minute' <= e.event_time + h.minutes * INTERVAL '1 minute'
            AND c.{candle_time} + INTERVAL '1 minute' >= e.event_time + h.minutes * INTERVAL '1 minute' - INTERVAL '90 seconds'
            AND CAST(c.close AS DOUBLE) > 0
          ORDER BY c.{candle_time} DESC LIMIT 1
        ) o ON TRUE
        ORDER BY e.event_time, e.coin, e.dex, e.trade_id, h.minutes"""
    )

    frame = connection.execute("SELECT * FROM event_responses").fetchdf()
    connection.close()
    if overlap_policy == "isolated" and not frame.empty:
        contaminated = frame["events_in_contamination_window"] > 1
        excluded_event_keys = frame.loc[contaminated, ["trade_id", "coin", "dex"]].drop_duplicates()
        before = len(frame)
        frame = frame.merge(excluded_event_keys.assign(_exclude=True), on=["trade_id", "coin", "dex"], how="left")
        frame = frame[frame["_exclude"].isna()].drop(columns=["_exclude"])
        excluded_events = int(excluded_event_keys.shape[0])
    else:
        before = len(frame)
        excluded_events = 0

    config = {
        "method": "last completed one-minute candle close at or before target",
        "market": market,
        "venue": venue,
        "minimum_quote_notional": min_quote_notional,
        "quote_unit": "instrument quote_symbol; no USD conversion applied",
        "from_date": from_date,
        "to_date": to_date,
        "horizons_minutes": sorted(set(horizons_minutes)),
        "overlap_policy": overlap_policy,
        "contamination_minutes": contamination_minutes,
        "max_events": max_events,
        "source_revision": _source_revision(data_root),
        "source_files": _source_signatures(data_root, fill_files + candle_files),
        "limitations": [
            "Observational responses do not establish causal market impact.",
            "One-minute closes cannot resolve sub-minute price paths.",
            "Missing observations are not interpolated; null responses are retained.",
            "This first local estimator reports descriptive summaries without confidence intervals or benchmark adjustment.",
        ],
    }
    run_id = hashlib.sha256(json.dumps(config, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:16]
    run_dir = output_root / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    frame.to_csv(run_dir / "event-responses.csv", index=False)
    by_group = []
    if not frame.empty:
        for (side, horizon), group in frame.groupby(["side", "horizon_minutes"], sort=True):
            observed = group["direction_adjusted_bps"].dropna().to_numpy(dtype=float)
            by_group.append({
                "side": side,
                "horizon_minutes": int(horizon),
                "eligible_events": int(len(group)),
                "observed_responses": int(observed.size),
                "missing_responses": int(len(group) - observed.size),
                "mean_direction_adjusted_bps": float(np.mean(observed)) if observed.size else None,
                "median_direction_adjusted_bps": float(np.median(observed)) if observed.size else None,
                "response_quantiles_bps": {str(q): float(np.quantile(observed, q)) for q in (0.1, 0.25, 0.5, 0.75, 0.9)} if observed.size else None,
                "confidence_interval": None,
            })
    summary = {
        "run_id": run_id,
        "computed_at_utc": datetime.now(timezone.utc).isoformat(),
        "configuration": config,
        "eligible_event_count_before_overlap": int(event_count),
        "excluded_overlapping_events": excluded_events,
        "eligible_event_horizon_rows": int(before),
        "reported_event_horizon_rows": int(len(frame)),
        "summaries": by_group,
        "artifacts": {"responses_csv": "event-responses.csv", "summary_json": "summary.json"},
    }
    temporary = run_dir / "summary.json.tmp"
    temporary.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(run_dir / "summary.json")
    return summary


def _source_revision(data_root: Path) -> str | None:
    manifest_path = data_root.parent / "manifests/source-files.json"
    if not manifest_path.is_file():
        return None
    return json.loads(manifest_path.read_text(encoding="utf-8")).get("revision")


def _source_signatures(data_root: Path, paths: list[Path]) -> list[dict[str, object]]:
    project_root = data_root.parent.parent
    log_path = data_root.parent / "manifests/ingestion-runs.jsonl"
    known: dict[str, dict[str, object]] = {}
    if log_path.is_file():
        for line in log_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            entry = json.loads(line)
            known[str(entry.get("local_path"))] = entry
    signatures = []
    for path in paths:
        relative = path.relative_to(project_root).as_posix()
        previous = known.get(relative, {})
        signatures.append({
            "path": relative,
            "size_bytes": path.stat().st_size,
            "sha256": previous.get("sha256"),
            "source_oid": previous.get("source_oid"),
        })
    return signatures
