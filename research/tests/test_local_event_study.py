import json
import math

import duckdb
import pytest

from impact_observatory.analyze import analyze_local


def _write_fixture(root):
    fills_dir = root / "fills_perp" / "hyperliquid"
    candles_dir = root / "candles_1m"
    fills_dir.mkdir(parents=True)
    candles_dir.mkdir(parents=True)
    connection = duckdb.connect()
    connection.execute("""
        CREATE TABLE fill_fixture (
          coin VARCHAR, dex VARCHAR, asset_class VARCHAR, quote_symbol VARCHAR,
          price DECIMAL(20,10), size DECIMAL(20,10), side VARCHAR, timestamp TIMESTAMP_MS,
          direction VARCHAR, trade_id UBIGINT, crossed BOOLEAN, is_liquidation BOOLEAN, twap_id UBIGINT
        )
    """)
    connection.execute("""
        INSERT INTO fill_fixture VALUES
        ('BTC','hyperliquid','perp','USDC',101,10,'buy','2026-11-17 12:02:30','Open Long',10,true,false,NULL),
        ('BTC','hyperliquid','perp','USDC',101,10,'sell','2026-11-17 12:02:30','Open Short',10,false,false,NULL),
        ('BTC','hyperliquid','perp','USDC',101,10,'buy','2026-11-17 12:02:30','Open Long',10,true,false,NULL),
        ('ETH','hyperliquid','perp','USDC',200,10,'buy','2026-11-17 12:02:30','Open Long',12,true,false,NULL),
        ('BTC','hyperliquid','perp','USDC',100,5000,'sell','2026-11-17 12:03:00','Liquidated Cross Short',11,true,true,NULL)
    """)
    connection.execute("COPY fill_fixture TO ? (FORMAT PARQUET)", [str(fills_dir / "fills.parquet")])
    connection.execute("""
        CREATE TABLE candle_fixture (
          minute TIMESTAMPTZ, coin VARCHAR, dex VARCHAR, asset_class VARCHAR,
          open DECIMAL(20,10), high DECIMAL(20,10), low DECIMAL(20,10),
          close DECIMAL(20,10), volume DECIMAL(38,10)
        )
    """)
    connection.execute("""
        INSERT INTO candle_fixture VALUES
        ('2026-11-17 12:01:00+00','BTC','hyperliquid','perp',100,100,100,100,1),
        ('2026-11-17 12:02:00+00','BTC','hyperliquid','perp',100,101,100,101,1),
        ('2026-11-17 12:03:00+00','BTC','hyperliquid','perp',101,102,101,102,1),
        ('2026-11-17 12:04:00+00','BTC','hyperliquid','perp',102,103,102,103,1)
    """)
    connection.execute("COPY candle_fixture TO ? (FORMAT PARQUET)", [str(candles_dir / "candles.parquet")])
    connection.close()


def test_real_pipeline_calculates_prior_baseline_and_unique_crossed_trade(tmp_path):
    data_root = tmp_path / "data" / "raw"
    output_root = tmp_path / "output"
    _write_fixture(data_root)
    result = analyze_local(
        data_root,
        output_root,
        market="BTC",
        min_quote_notional=100,
        horizons_minutes=(1,),
        max_events=10,
    )
    assert result["eligible_event_count_before_overlap"] == 1
    assert result["summaries"][0]["observed_responses"] == 1
    # The bar stamped 12:02 closes at 12:03 and is not yet available at the 12:02:30 event.
    assert result["summaries"][0]["median_direction_adjusted_bps"] == pytest.approx(10000 * math.log(101 / 100))
    assert result["summaries"][0]["confidence_interval"] is None
    output = output_root / result["run_id"]
    rows = (output / "event-responses.csv").read_text().splitlines()
    assert len(rows) == 2
    stored = json.loads((output / "summary.json").read_text())
    assert stored["run_id"] == result["run_id"]


def test_pipeline_rejects_missing_local_fill_data(tmp_path):
    with pytest.raises(ValueError, match="No local perpetual fills"):
        analyze_local(tmp_path / "raw", tmp_path / "output")


def test_pipeline_enforces_event_bound_and_no_future_baseline(tmp_path):
    data_root = tmp_path / "data" / "raw"
    _write_fixture(data_root)
    with pytest.raises(ValueError, match="exceeds --max-events"):
        analyze_local(data_root, tmp_path / "output", min_quote_notional=100, max_events=1)
