"""No feature for day T may use sales after day T-28 (spec rules 1 and 2)."""
import numpy as np
import pandas as pd
import pytest

from src.features import SALES_FEATURES, build_features
from src.panel import Panel

HORIZON = 28


def _with_sales(panel: Panel, sales: np.ndarray) -> Panel:
    return Panel(panel.series, sales, panel.price, panel.calendar)


@pytest.mark.parametrize("day", [100, 1000, 1858, 1914, 1941, 1969])
def test_features_ignore_sales_after_t_minus_28(panel, day):
    baseline = build_features(panel, np.array([day]))
    corrupted = panel.sales.copy()
    first_forbidden = day - HORIZON  # column index of day T-27
    corrupted[:, first_forbidden:] = np.random.default_rng(0).integers(
        1000, 9000, corrupted[:, first_forbidden:].shape
    )
    pd.testing.assert_frame_equal(baseline, build_features(_with_sales(panel, corrupted), np.array([day])))


def test_features_do_use_allowed_sales(panel):
    """Guards against a vacuous test: changing days T-28, T-35 and T-42 must change sales features."""
    day = 1000
    changed = panel.sales.copy()
    for lag in (HORIZON, 35, 42):
        changed[:, day - lag - 1] += 500
    before = build_features(panel, np.array([day]))
    after = build_features(_with_sales(panel, changed), np.array([day]))
    for col in SALES_FEATURES:
        assert not np.allclose(before[col], after[col]), col


def test_lag_values_are_exact(panel):
    day = 500
    X = build_features(panel, np.array([day]))
    for lag in (28, 35, 42):
        np.testing.assert_array_equal(X[f"lag_{lag}"], panel.sales[:, day - lag - 1])
    np.testing.assert_allclose(X["roll_mean_7"], panel.sales[:, day - 28 - 7 : day - 28].mean(axis=1),
                               rtol=1e-5)


def test_full_horizon_features_exist_at_forecast_time(panel):
    origin = panel.n_days
    X = build_features(panel, np.arange(origin + 1, origin + HORIZON + 1))
    assert not X[SALES_FEATURES].isna().any().any()


def test_days_beyond_horizon_have_no_recent_sales(panel):
    X = build_features(_with_sales(panel, panel.sales[:, :1900]), np.array([1929]))
    assert X["lag_28"].isna().all()
