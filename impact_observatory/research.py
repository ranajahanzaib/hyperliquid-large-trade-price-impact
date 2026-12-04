"""Small, independently verifiable event-study primitives."""

from __future__ import annotations

import math
from collections.abc import Sequence


def log_return_bps(baseline: float, observed: float) -> float:
    """Return continuously compounded price response in basis points."""
    if not (math.isfinite(baseline) and math.isfinite(observed)) or baseline <= 0 or observed <= 0:
        raise ValueError("Prices must be finite and positive")
    return 10_000.0 * math.log(observed / baseline)


def direction_adjusted_bps(baseline: float, observed: float, side: str) -> float:
    """Positive means movement in aggressor direction (buy/sell)."""
    sign = {"buy": 1.0, "sell": -1.0}.get(side.lower())
    if sign is None:
        raise ValueError("side must be 'buy' or 'sell'")
    return sign * log_return_bps(baseline, observed)


def latest_prior_value(
    times: Sequence[int], values: Sequence[float], target: int, max_age: int
) -> tuple[float, int] | None:
    """Select an observed value at/before target, bounded by max_age; never interpolate."""
    if len(times) != len(values):
        raise ValueError("times and values must have equal length")
    prior = [(time, value) for time, value in zip(times, values, strict=True) if time <= target]
    if not prior:
        return None
    time, value = max(prior, key=lambda item: item[0])
    if target - time > max_age:
        return None
    return value, time


def rolling_percentile_threshold(prior_notionals: Sequence[float], percentile: float, minimum: int = 100) -> float | None:
    """Threshold from prior observations only; caller must pass a strictly lagged window."""
    if not 0 < percentile < 100:
        raise ValueError("percentile must be between 0 and 100")
    valid = sorted(x for x in prior_notionals if math.isfinite(x) and x > 0)
    if len(valid) < minimum:
        return None
    rank = (len(valid) - 1) * percentile / 100
    lower = math.floor(rank)
    upper = math.ceil(rank)
    if lower == upper:
        return valid[lower]
    weight = rank - lower
    return valid[lower] * (1 - weight) + valid[upper] * weight


def spread_bps(best_bid: float, best_ask: float) -> float:
    """Quoted spread in bps from sampled best bid/ask prices."""
    if not all(map(math.isfinite, (best_bid, best_ask))) or best_bid <= 0 or best_ask < best_bid:
        raise ValueError("Invalid best bid/ask")
    mid = (best_bid + best_ask) / 2
    return 10_000 * (best_ask - best_bid) / mid


def book_imbalance(bid_depth: float, ask_depth: float) -> float | None:
    """Displayed bid/ask imbalance, or None for a zero/invalid denominator."""
    if bid_depth < 0 or ask_depth < 0 or not all(map(math.isfinite, (bid_depth, ask_depth))):
        raise ValueError("Depth must be finite and nonnegative")
    total = bid_depth + ask_depth
    return (bid_depth - ask_depth) / total if total else None
