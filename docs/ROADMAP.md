# Roadmap

Impact Observatory is an early-stage, read-only research application. It provides source-file discovery, bounded local data retrieval, schema inspection, descriptive event-study calculations, source/local coverage reporting, and a responsive research interface. Study outputs are not yet shown in the interface.

## Available now

- Discover and pin a Hugging Face dataset snapshot.
- Inspect a selected file and retrieve it with a configurable per-file size limit.
- Run a local descriptive study on compatible fill and one-minute candle files.
- Query source and local dataset coverage through the read-only API.
- Review the methodology, provenance, and current data limitations.

## Next areas of work

- Validate fill and order-book schemas against real source partitions.
- Add canonical data storage and richer quality diagnostics.
- Extend event definitions, overlap analysis, benchmark comparisons, and statistical uncertainty.
- Expose reproducible study outputs through the API and interface.
- Add liquidity recovery analysis and verified responsive/accessibility coverage.
- Expand integration tests and performance measurements.

Empirical findings will only be added after the relevant source data and calculations have been validated. See [limitations](LIMITATIONS.md) and [methodology](METHODOLOGY.md) for the current research boundaries.
