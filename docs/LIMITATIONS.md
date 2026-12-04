# Limitations

- The API currently serves health and coverage only; event studies are not yet exposed to or rendered by the frontend.
- Source inventory is not a substitute for a full Parquet schema, row-count, precision, uniqueness, and temporal-coverage audit. Direct schema inspection has covered one candle partition; fills and order books still need inspection.
- HF snapshot coverage and live Reservoir coverage can differ.
- Large daily fill partitions may exceed the default retrieval limit. The selected-file workflow is explicit and bounded.
- Exceptional executions need classification beyond the ordinary `crossed = true` rule.
- Stablecoin and HIP-3 collateral values are not automatically USD equivalent.
- One-minute candles do not support sub-minute midprice response claims.
- Minute order-book snapshots do not reveal continuous book dynamics.
- Observational event studies do not demonstrate causality.
- No empirical event-study findings or performance benchmarks are claimed. Responsive layouts have not been systematically audited.
- The local event-study pipeline has only been validated against synthetic test Parquet; no real fill partition is currently present.
