"""Leakage-safe features. For day T, sales-based features use sales up to T-28 only.

Calendar fields and sell prices of the forecast window are treated as known in advance (planned).
Rows are ordered by series, then by the requested days.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import load_config
from src.panel import Panel

CALENDAR_FEATURES = ["weekday", "month", "week_of_year", "has_event", "event_type", "snap"]
PRICE_FEATURES = ["price", "price_change_4w", "price_rel_mean"]
SALES_FEATURES = [
    "lag_28", "lag_35", "lag_42", "roll_mean_7", "roll_std_7", "roll_mean_28", "roll_std_28",
]
CATEGORICAL_FEATURES = ["item_id", "store_id", "dept_id"]
FEATURES = CALENDAR_FEATURES + PRICE_FEATURES + SALES_FEATURES + CATEGORICAL_FEATURES
EVENT_TYPES = ["Cultural", "National", "Religious", "Sporting"]


def category_levels(series: pd.DataFrame) -> dict[str, list[str]]:
    return {c: sorted(series[c].unique().tolist()) for c in CATEGORICAL_FEATURES}


def _shift(a: np.ndarray, n: int) -> np.ndarray:
    """Move values n days later along axis 1, filling the start with NaN."""
    out = np.full_like(a, np.nan)
    out[:, n:] = a[:, :-n]
    return out


def _sales_matrices(panel: Panel, n_cal: int):
    """Yield (name, series x calendar-days matrix) for each sales feature."""
    cfg = load_config()["features"]
    sales = np.full((len(panel.series), n_cal), np.nan, dtype=np.float32)
    n = min(panel.n_days, n_cal)
    sales[:, :n] = panel.sales[:, :n]
    for lag in cfg["lags"]:
        yield f"lag_{lag}", _shift(sales, lag)
    shifted = pd.DataFrame(_shift(sales, cfg["rolling_shift"]).T)
    for window in cfg["rolling_windows"]:
        rolling = shifted.rolling(window, min_periods=window)
        yield f"roll_mean_{window}", rolling.mean().to_numpy(dtype=np.float32).T
        yield f"roll_std_{window}", rolling.std().to_numpy(dtype=np.float32).T


def _price_matrices(panel: Panel):
    days = load_config()["features"]["price_avg_weeks"] * 7
    price = panel.price
    frame = pd.DataFrame(price.T)
    previous = frame.shift(1).rolling(days, min_periods=1).mean().to_numpy(dtype=np.float32).T
    history_mean = frame.expanding(min_periods=1).mean().to_numpy(dtype=np.float32).T
    yield "price", price
    yield "price_change_4w", price / previous - 1
    yield "price_rel_mean", price / history_mean - 1


def build_features(panel: Panel, days: np.ndarray, levels: dict | None = None) -> pd.DataFrame:
    """Feature table for every series on each day number in `days` (1-based, within the calendar)."""
    days = np.asarray(days, dtype=int)
    cal = panel.calendar
    n_cal = len(cal)
    if days.min() < 1 or days.max() > n_cal:
        raise ValueError(f"days must be within 1..{n_cal}")
    cols = days - 1
    n_series, n_days = len(panel.series), len(days)
    data: dict[str, object] = {}

    rows = cal.iloc[cols]
    event = rows.event_type_1
    calendar_values = {
        "weekday": rows.wday.to_numpy(np.int8),
        "month": rows.month.to_numpy(np.int8),
        "week_of_year": rows.date.dt.isocalendar().week.to_numpy(np.int8),
        "has_event": event.notna().to_numpy(np.int8),
        "event_type": (pd.Categorical(event, categories=EVENT_TYPES).codes + 1).astype(np.int8),
        "snap": rows.snap_CA.to_numpy(np.int8),
    }
    for name, values in calendar_values.items():
        data[name] = np.tile(values, n_series)

    for name, matrix in _price_matrices(panel):
        data[name] = matrix[:, cols].ravel()
    for name, matrix in _sales_matrices(panel, n_cal):
        data[name] = matrix[:, cols].ravel()

    levels = levels or category_levels(panel.series)
    for name in CATEGORICAL_FEATURES:
        codes = pd.Categorical(panel.series[name], categories=levels[name]).codes
        data[name] = pd.Categorical.from_codes(np.repeat(codes, n_days), categories=levels[name])
    return pd.DataFrame(data)[FEATURES]
