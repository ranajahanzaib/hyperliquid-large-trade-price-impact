# Methodology and interpretation

## Event return

For baseline price `P0` and a valid later observation `Pt`, raw response is `10,000 × ln(Pt / P0)` basis points. Direction-adjusted response multiplies this by +1 for a buy and −1 for a sell. It describes movement in the aggressor direction. Execution displacement is a separate quantity and should not substitute for the pre-event baseline.

The current calculation library rejects nonpositive or non-finite prices. Timestamp alignment chooses an observed pre-target value within a configured age bound and never interpolates. Same-timestamp ordering is unresolved unless source ordering proves it.

## Large trade thresholds

Absolute notional thresholds are easy to interpret but not comparable across markets. Historical percentile thresholds must use strictly prior eligible trades. Relative market-volume windows must exclude the event itself. Quote conversion, event type, minimum history, and threshold date belong in the provenance of every event.

## Market adjustment and inference

Unadjusted response, direction-adjusted response, benchmark-adjusted abnormal return, and matched-control difference are distinct estimands. Benchmark coefficients must be fitted on pre-event observations. Matching and regression control observable associations; neither proves causality. Dependence from clustered/overlapping events must inform uncertainty.

## Liquidity and persistence

Spread and depth metrics describe sampled order books. Because source snapshots are roughly one minute apart, recovery is only observed at that sampling resolution. A missing snapshot is not evidence of either recovery or depletion. Persistence ratios are unstable when their reference response is near zero and should be suppressed in that case. Incomplete follow-up is censored.

The dashboard currently has no study estimates connected. These definitions are design requirements and implemented calculation primitives, not empirical results.
