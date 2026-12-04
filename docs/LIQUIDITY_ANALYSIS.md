# Liquidity analysis

The Rust helper calculates quoted spread and displayed-depth imbalance from supplied values. There is no order-book Parquet parser, depth-band calculation, recovery estimator, or dashboard integration yet. Source order books contain sampled levels; missing levels are not evidence of zero liquidity outside the displayed range. Report snapshot timestamp and event-relative staleness for every measurement.
