# Overlapping events

The local analyzer supports `all` events and a window-isolated policy. In `all`, events are retained and each event records the number of other selected events within the configured contamination window. In `isolated`, events with another selected event in that window are excluded from response calculations. The pipeline reports counts and does not present inferential confidence intervals.

First-event clusters with signed flow and duration, explicitly defined same-direction bursts, and dependence-aware uncertainty are outside the current implementation. Burst groups are not parent orders unless reliable source identifiers support that interpretation.
