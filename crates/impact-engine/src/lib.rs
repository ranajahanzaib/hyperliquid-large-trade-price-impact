//! Deterministic event-study calculations with strict observation validity.

/// Continuously compounded response in basis points.
pub fn log_return_bps(baseline: f64, observed: f64) -> Option<f64> {
    (baseline.is_finite() && observed.is_finite() && baseline > 0.0 && observed > 0.0)
        .then(|| 10_000.0 * (observed / baseline).ln())
}

/// Direction-adjusted return: positive means movement in the aggressor's direction.
pub fn direction_adjusted_bps(baseline: f64, observed: f64, is_buy: bool) -> Option<f64> {
    log_return_bps(baseline, observed).map(|value| if is_buy { value } else { -value })
}

/// Quoted spread from a sampled best bid/ask snapshot, in basis points.
pub fn spread_bps(best_bid: f64, best_ask: f64) -> Option<f64> {
    if !best_bid.is_finite() || !best_ask.is_finite() || best_bid <= 0.0 || best_ask < best_bid {
        return None;
    }
    let mid = (best_bid + best_ask) / 2.0;
    Some(10_000.0 * (best_ask - best_bid) / mid)
}

/// Imbalance of displayed bid and ask depth; absent when total depth is zero.
pub fn book_imbalance(bid: f64, ask: f64) -> Option<f64> {
    if !bid.is_finite() || !ask.is_finite() || bid < 0.0 || ask < 0.0 || bid + ask == 0.0 {
        return None;
    }
    Some((bid - ask) / (bid + ask))
}

/// Select the most recent valid observation at or before target within max_age.
pub fn latest_prior<T: Copy>(
    observations: &[(i64, T)],
    target: i64,
    max_age: i64,
) -> Option<(i64, T)> {
    observations
        .iter()
        .filter(|(timestamp, _)| *timestamp <= target && target - *timestamp <= max_age)
        .max_by_key(|(timestamp, _)| *timestamp)
        .copied()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn returns_match_reference_and_direction() {
        let move_up = log_return_bps(100.0, 101.0).unwrap();
        assert!((move_up - 99.5033).abs() < 0.001);
        assert!(direction_adjusted_bps(100.0, 101.0, true).unwrap() > 0.0);
        assert!(direction_adjusted_bps(100.0, 101.0, false).unwrap() < 0.0);
    }

    #[test]
    fn rejects_bad_prices_and_handles_zero_depth() {
        assert_eq!(log_return_bps(0.0, 101.0), None);
        assert_eq!(book_imbalance(0.0, 0.0), None);
        assert_eq!(spread_bps(101.0, 100.0), None);
    }

    #[test]
    fn prior_alignment_is_bounded_and_never_uses_future_values() {
        let points = [(100, 4), (130, 5)];
        assert_eq!(latest_prior(&points, 120, 30), Some((100, 4)));
        assert_eq!(latest_prior(&points, 120, 19), None);
    }
}
