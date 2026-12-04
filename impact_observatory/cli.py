"""Command line for remote metadata discovery and bounded data retrieval."""

from __future__ import annotations

import json
import hashlib
from datetime import date, datetime, timezone
from pathlib import Path

import typer
import duckdb
from huggingface_hub import HfApi, hf_hub_download
import pyarrow.parquet as pq
from impact_observatory.analyze import analyze_local

app = typer.Typer(no_args_is_help=True, help="Discover and selectively ingest Reservoir files.")
REPO = "Hydromancer/hyperliquid-reservoir"
DATASETS = {"fills_perp", "candles_1m", "orderbooks_perps"}
ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/manifests/source-files.json"
DATA_ROOT = ROOT / "data/raw"
INGESTION_LOG = ROOT / "data/manifests/ingestion-runs.jsonl"

REQUIRED_COLUMNS = {
    "fills_perp": {"coin", "dex", "price", "size", "side", "timestamp", "trade_id", "crossed"},
    "candles_1m": {"coin", "dex", "asset_class", "close", "volume"},
    "orderbooks_perps": {"bids", "asks"},
}


@app.command()
def discover(refresh: bool = typer.Option(False, help="Refresh the Hugging Face file inventory")) -> None:
    """Discover remote file paths, sizes, and revisions without downloading data."""
    if MANIFEST.exists() and not refresh:
        typer.echo(f"Using cached manifest: {MANIFEST}")
        typer.echo(f"Files: {len(json.loads(MANIFEST.read_text())['files'])}")
        return
    api = HfApi()
    info = api.dataset_info(REPO, files_metadata=True)
    files = []
    for item in api.list_repo_tree(REPO, repo_type="dataset", recursive=True, expand=True):
        if not hasattr(item, "path") or not item.path.endswith(".parquet"):
            continue
        dataset = item.path.split("/", 1)[0]
        if dataset not in DATASETS:
            continue
        files.append({"path": item.path, "size_bytes": getattr(item, "size", None), "oid": getattr(item, "blob_id", None)})
    payload = {
        "source": f"https://huggingface.co/datasets/{REPO}",
        "revision": info.sha,
        "license": getattr(info.card_data, "license", None) or "cc-by-4.0",
        "discovered_at_utc": datetime.now(timezone.utc).isoformat(),
        "files": sorted(files, key=lambda f: f["path"]),
    }
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(payload, indent=2) + "\n")
    typer.echo(f"Discovered {len(files)} Parquet files at revision {info.sha}.")
    typer.echo(f"Manifest: {MANIFEST}")


@app.command()
def plan(
    dataset: str = typer.Option("fills_perp", help="One of fills_perp, candles_1m, orderbooks_perps"),
    venue: str = typer.Option("hyperliquid", help="Venue folder, when applicable"),
    day: str = typer.Option("", help="UTC day YYYY-MM-DD; defaults to latest available"),
) -> None:
    """Print a one-file retrieval plan and estimated source size."""
    _validate_dataset(dataset)
    if not MANIFEST.exists():
        raise typer.BadParameter("Run `impact discover` first")
    rows = [f for f in json.loads(MANIFEST.read_text())["files"] if f["path"].startswith(dataset + "/")]
    if dataset == "fills_perp":
        rows = [f for f in rows if f["path"].startswith(f"{dataset}/{venue}/")]
    if day:
        try:
            date.fromisoformat(day)
        except ValueError as exc:
            raise typer.BadParameter("day must use YYYY-MM-DD") from exc
        rows = [f for f in rows if day in f["path"]]
    if not rows:
        raise typer.BadParameter("No matching files in discovered source coverage")
    chosen = max(rows, key=lambda f: f["path"])
    typer.echo(json.dumps({**chosen, "source_revision": json.loads(MANIFEST.read_text())["revision"], "download": False}, indent=2))
    size = chosen.get("size_bytes")
    if size is not None:
        typer.echo(f"Estimated download: {size / 1_000_000:.1f} MB. No download was started.")


@app.command()
def ingest(
    dataset: str = typer.Option(...),
    venue: str = typer.Option("hyperliquid"),
    day: str = typer.Option(..., help="UTC day YYYY-MM-DD"),
    max_mb: int = typer.Option(50, min=1, max=100_000, help="Hard per-file download limit"),
) -> None:
    """Download exactly one selected Parquet file, refusing files above max-mb."""
    _validate_dataset(dataset)
    date.fromisoformat(day)
    if not MANIFEST.exists():
        raise typer.BadParameter("Run `impact discover` first")
    manifest = json.loads(MANIFEST.read_text())
    matches = [f for f in manifest["files"] if f["path"].startswith(dataset + "/") and day in f["path"]]
    if dataset == "fills_perp":
        matches = [f for f in matches if f["path"].startswith(f"{dataset}/{venue}/")]
    if len(matches) != 1:
        raise typer.BadParameter(f"Expected one matching file; found {len(matches)}")
    row = matches[0]
    size = row.get("size_bytes")
    if size is not None and size > max_mb * 1_000_000:
        raise typer.BadParameter(f"File is {size / 1_000_000:.1f} MB, over --max-mb {max_mb}; choose another file or raise the limit explicitly")
    local = Path(hf_hub_download(REPO, row["path"], repo_type="dataset", revision=manifest["revision"], local_dir=DATA_ROOT))
    report = inspect_parquet(local, dataset)
    report.update({
        "source": manifest["source"],
        "revision": manifest["revision"],
        "source_path": row["path"],
        "source_oid": row.get("oid"),
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "local_path": local.relative_to(ROOT).as_posix(),
        "sha256": _sha256(local),
    })
    INGESTION_LOG.parent.mkdir(parents=True, exist_ok=True)
    with INGESTION_LOG.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(report, sort_keys=True) + "\n")
    typer.echo(json.dumps(report, indent=2))


@app.command()
def inspect(path: str = typer.Argument(..., help="Path to a local Parquet file under data/raw")) -> None:
    """Inspect a downloaded Parquet file's schema, row count, and timestamp coverage."""
    candidate = (ROOT / path).resolve()
    try:
        candidate.relative_to(DATA_ROOT.resolve())
    except ValueError as exc:
        raise typer.BadParameter("inspect only accepts paths inside data/raw") from exc
    if not candidate.is_file() or candidate.suffix != ".parquet":
        raise typer.BadParameter("path must name an existing local .parquet file")
    dataset = next((name for name in DATASETS if candidate.relative_to(DATA_ROOT).parts[0] == name), None)
    if dataset is None:
        raise typer.BadParameter("file is not in a recognized dataset directory")
    typer.echo(json.dumps(inspect_parquet(candidate, dataset), indent=2))


@app.command()
def analyze(
    market: str = typer.Option("", help="Exact market identifier, e.g. BTC or xyz:MSFT"),
    venue: str = typer.Option("", help="Exact source venue identifier"),
    min_quote_notional: float = typer.Option(100_000, min=0, help="Threshold in the market's quote currency; not normalized USD"),
    from_date: str = typer.Option("", help="Inclusive UTC date YYYY-MM-DD"),
    to_date: str = typer.Option("", help="Inclusive UTC end date YYYY-MM-DD"),
    overlap_policy: str = typer.Option("all", help="all or isolated"),
    contamination_minutes: int = typer.Option(15, min=1),
    max_events: int = typer.Option(100_000, min=1, max=2_000_000),
    horizons: str = typer.Option("1,5,15,30,60", help="Comma-separated minute horizons"),
    memory_limit: str = typer.Option("2GB", help="DuckDB memory limit, e.g. 2GB"),
) -> None:
    """Run a bounded descriptive event study on local fills and 1-minute candles."""
    try:
        parsed_horizons = tuple(sorted({int(value.strip()) for value in horizons.split(",") if value.strip()}))
        summary = analyze_local(
            DATA_ROOT,
            ROOT / "data/aggregates/runs",
            market=market or None,
            venue=venue or None,
            min_quote_notional=min_quote_notional,
            from_date=from_date or None,
            to_date=to_date or None,
            horizons_minutes=parsed_horizons,
            overlap_policy=overlap_policy,  # validated by the analysis layer
            contamination_minutes=contamination_minutes,
            max_events=max_events,
            memory_limit=memory_limit,
        )
    except (ValueError, duckdb.Error) as exc:
        raise typer.BadParameter(str(exc)) from exc
    typer.echo(json.dumps(summary, indent=2))


def inspect_parquet(path: Path, dataset: str) -> dict:
    parquet = pq.ParquetFile(path)
    schema = parquet.schema_arrow
    columns = set(schema.names)
    missing = sorted(REQUIRED_COLUMNS[dataset] - columns)
    if missing:
        raise typer.BadParameter(f"Schema validation failed for {dataset}; missing columns: {', '.join(missing)}")
    timestamp_column = next((name for name in ("timestamp", "minute", "block_time_ms") if name in columns), None)
    timestamp_type = str(schema.field(timestamp_column).type) if timestamp_column else None
    coverage = None
    if timestamp_column:
        import pyarrow.compute as pc

        values = parquet.read(columns=[timestamp_column])[timestamp_column]
        bounds = pc.min_max(values).as_py()
        coverage = {"min": str(bounds["min"]), "max": str(bounds["max"])}
    return {
        "dataset": dataset,
        "file_size_bytes": path.stat().st_size,
        "row_count": parquet.metadata.num_rows,
        "row_groups": parquet.metadata.num_row_groups,
        "columns": [{"name": field.name, "type": str(field.type), "nullable": field.nullable} for field in schema],
        "timestamp_column": timestamp_column,
        "timestamp_type": timestamp_type,
        "timestamp_coverage": coverage,
        "schema_valid": True,
    }


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _validate_dataset(value: str) -> None:
    if value not in DATASETS:
        raise typer.BadParameter(f"dataset must be one of {', '.join(sorted(DATASETS))}")


if __name__ == "__main__":
    app()
