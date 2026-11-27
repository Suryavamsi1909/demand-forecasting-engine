"""RMSSE (Root Mean Squared Scaled Error), revenue weights, pinball loss and interval coverage.

The weighted RMSSE here is a subset version of the M5 WRMSSE (Weighted RMSSE): item-store level only,
three stores, one category. It is not comparable to the official leaderboard.
"""
from __future__ import annotations

import numpy as np

QUANTILE_COLS = {0.1: "q10", 0.5: "q50", 0.9: "q90"}


def rmsse_scale(train: np.ndarray) -> np.ndarray:
    """Mean squared one-day change per series, counted from each series' first sale."""
    started = np.maximum.accumulate(train > 0, axis=1)
    diff2 = np.diff(train.astype(np.float64), axis=1) ** 2
    valid = started[:, :-1]
    n = valid.sum(axis=1)
    return np.divide((diff2 * valid).sum(axis=1), n, out=np.full(len(train), np.nan), where=n > 0)


def rmsse(actual: np.ndarray, forecast: np.ndarray, scale: np.ndarray) -> np.ndarray:
    """Per-series RMSSE; NaN where the scale is zero or undefined."""
    mse = ((actual - forecast) ** 2).mean(axis=1)
    ok = np.nan_to_num(scale) > 0
    return np.sqrt(np.divide(mse, scale, out=np.full(len(mse), np.nan), where=ok))


def revenue_weights(train: np.ndarray, price: np.ndarray, window: int = 28) -> np.ndarray:
    """Each series' share of revenue over the last `window` training days."""
    revenue = np.nansum(train[:, -window:] * price[:, -window:], axis=1).astype(np.float64)
    return revenue / revenue.sum()


def weighted_mean(values: np.ndarray, weights: np.ndarray) -> float:
    ok = ~np.isnan(values)
    if weights[ok].sum() == 0:
        return float("nan")
    return float(np.average(values[ok], weights=weights[ok]))


def pinball(actual: np.ndarray, forecast: np.ndarray, alpha: float) -> np.ndarray:
    """Element-wise pinball (quantile) loss."""
    diff = actual - forecast
    return np.maximum(alpha * diff, (alpha - 1) * diff)


def coverage(actual: np.ndarray, low: np.ndarray, high: np.ndarray) -> float:
    """Share of actuals inside [low, high]."""
    return float(((actual >= low) & (actual <= high)).mean())


def evaluate(actual: np.ndarray, preds: dict[str, np.ndarray], scale: np.ndarray, weights: np.ndarray,
             mask: np.ndarray | None = None) -> dict[str, float]:
    """All headline metrics for the series selected by `mask`."""
    m = np.ones(len(actual), dtype=bool) if mask is None else mask
    scores = rmsse(actual[m], preds["point"][m], scale[m])
    out = {
        "wrmsse_subset": weighted_mean(scores, weights[m]),
        "rmsse_mean": float(np.nanmean(scores)),
    }
    for alpha, col in QUANTILE_COLS.items():
        out[f"pinball_{col}"] = float(pinball(actual[m], preds[col][m], alpha).mean())
    out["pinball_mean"] = float(np.mean([out[f"pinball_{c}"] for c in QUANTILE_COLS.values()]))
    out["coverage_80"] = coverage(actual[m], preds["q10"][m], preds["q90"][m])
    return out
