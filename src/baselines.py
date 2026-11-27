"""Baselines: seasonal naive and ETS (Error, Trend, Seasonality), with normal-theory intervals."""
from __future__ import annotations

import time
import warnings

import numpy as np
from joblib import Parallel, delayed

from src.config import load_config, setup_mlflow
from src.forecasts import folds, save_preds, score_fold
from src.panel import load_panel

Z90 = 1.2815515655446004  # standard normal 90th percentile
M = 7


def _bands(mean: np.ndarray, sd: np.ndarray) -> dict[str, np.ndarray]:
    point = np.clip(mean, 0, None)
    return {
        "point": point, "q50": point,
        "q10": np.clip(mean - Z90 * sd, 0, None), "q90": np.clip(mean + Z90 * sd, 0, None),
    }


def seasonal_naive(history: np.ndarray, horizon: int, resid_days: int = 365) -> dict[str, np.ndarray]:
    """Repeat the last observed week. history: (series, days) up to the forecast origin."""
    history = np.atleast_2d(history)
    steps = np.arange(horizon)
    mean = history[:, -M:][:, steps % M]
    recent = history[:, -(resid_days + M) :]
    resid = recent[:, M:] - recent[:, :-M]
    sigma = np.sqrt((resid.astype(np.float64) ** 2).mean(axis=1))
    sd = sigma[:, None] * np.sqrt(steps // M + 1)
    return _bands(mean, sd)


def ets_one(history: np.ndarray, horizon: int) -> tuple[np.ndarray, np.ndarray] | None:
    """ETS(A,N,A): additive error, no trend, additive weekly season. Returns (mean, sd) or None."""
    from statsmodels.tsa.holtwinters import ExponentialSmoothing

    nonzero = np.flatnonzero(history)
    if len(nonzero) == 0:
        return None
    y = history[nonzero[0] :].astype(np.float64)
    if len(y) < 4 * M or y.std() == 0:
        return None
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fit = ExponentialSmoothing(
            y, trend=None, seasonal="add", seasonal_periods=M, initialization_method="heuristic"
        ).fit()
    mean = np.asarray(fit.forecast(horizon))
    if not np.isfinite(mean).all():
        return None
    alpha = fit.params["smoothing_level"]
    gamma = fit.params["smoothing_seasonal"]
    sigma2 = fit.sse / len(y)
    h = np.arange(1, horizon + 1)
    k = (h - 1) // M
    var = sigma2 * (1 + alpha**2 * (h - 1) + gamma * k * (2 * alpha + gamma))
    return mean, np.sqrt(var)


def ets_forecast(history: np.ndarray, horizon: int, history_days: int, n_jobs: int) -> tuple[dict, int]:
    """Per-series ETS; series that cannot be fitted fall back to seasonal naive."""
    recent = history[:, -history_days:]
    results = Parallel(n_jobs=n_jobs, batch_size=64)(delayed(ets_one)(row, horizon) for row in recent)
    preds = seasonal_naive(history, horizon)
    fallback = 0
    for i, res in enumerate(results):
        if res is None:
            fallback += 1
            continue
        for key, value in _bands(*res).items():
            preds[key][i] = value
    return preds, fallback


def run() -> None:
    import mlflow

    cfg = load_config()
    horizon = cfg["forecast"]["horizon"]
    ets_cfg = cfg["baselines"]["ets"]
    panel = load_panel()
    setup_mlflow("baselines")
    for fold in folds():
        history = panel.sales[:, : fold["train_end"]]
        for model in ("seasonal_naive", "ets"):
            start = time.time()
            if model == "ets":
                preds, fallback = ets_forecast(history, horizon, ets_cfg["history_days"], ets_cfg["n_jobs"])
            else:
                preds, fallback = seasonal_naive(history, horizon), 0
            seconds = time.time() - start
            save_preds(model, fold["name"], preds)
            scores = score_fold(panel, fold, preds)
            with mlflow.start_run(run_name=f"{model}-{fold['name']}"):
                params = {"model": model, "fold": fold["name"], "train_end": fold["train_end"]}
                if model == "ets":
                    params |= {"mode": "per_series", "history_days": ets_cfg["history_days"],
                               "spec": "ETS(A,N,A), period 7", "fallback_series": fallback}
                mlflow.log_params(params)
                mlflow.log_metrics(scores | {"fit_seconds": seconds})
            print(f"{model} {fold['name']} {seconds:.0f}s fallback={fallback} " +
                  " ".join(f"{k}={v:.4f}" for k, v in scores.items()), flush=True)
