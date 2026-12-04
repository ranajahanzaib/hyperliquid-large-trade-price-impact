# Data model

The current pipeline reads selected source Parquet files directly and writes run-scoped CSV and JSON summaries; it does not create canonical tables. A canonical model will need schemas for trades, candles, sampled order books, events, responses, research runs, provenance, and quality diagnostics. JavaScript-facing identifiers should remain strings, source decimals and timestamp precision should be preserved, and each event result should record its source files, observation time, staleness, event definition, and quality flags.
