import pytest

from impact_observatory.research import (
    book_imbalance,
    direction_adjusted_bps,
    latest_prior_value,
    log_return_bps,
    rolling_percentile_threshold,
    spread_bps,
)


def test_log_return_and_aggressor_direction_reference_example():
    assert log_return_bps(100.0, 101.0) == pytest.approx(99.5033, abs=0.001)
    assert direction_adjusted_bps(100.0, 101.0, "buy") > 0
    assert direction_adjusted_bps(100.0, 101.0, "sell") < 0


def test_bad_prices_and_unknown_side_are_rejected():
    with pytest.raises(ValueError):
        log_return_bps(0, 100)
    with pytest.raises(ValueError):
        direction_adjusted_bps(100, 101, "long")


def test_asof_is_prior_only_and_staleness_bounded():
    assert latest_prior_value([10, 20], [1.0, 2.0], 19, 10) == (1.0, 10)
    assert latest_prior_value([10, 20], [1.0, 2.0], 20, 10) == (2.0, 20)
    assert latest_prior_value([10], [1.0], 21, 10) is None


def test_threshold_requires_prior_sample_and_interpolates_quantile():
    assert rolling_percentile_threshold([1, 2, 3], 50, minimum=4) is None
    assert rolling_percentile_threshold([1, 2, 3], 50, minimum=3) == 2


def test_book_metrics_handle_zero_denominator_and_invalid_inputs():
    assert spread_bps(99.0, 101.0) == pytest.approx(200)
    assert book_imbalance(0, 0) is None
    assert book_imbalance(3, 1) == pytest.approx(0.5)
