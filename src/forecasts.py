"""Save and load forecasts, and score them on a fold. All models share this format."""
from __future__ import annotations

import numpy as np

from src.config import load_config, path
from src.metrics import evaluate, revenue_weights, rmsse_scale
from src.panel import Panel

KEYS = ("point", "q10", "q50", "q90")


def folds() -> list[dict]:
    return load_config()["forecast"]["folds"]


def save_preds(model: str, fold: str, preds: dict[str, np.ndarray]) -> None:
    out = path("processed") / "preds"
    out.mkdir(exist_ok=True)
    np.savez_compressed(out / f"{model}_{fold}.npz", **{k: preds[k].astype(np.float32) for k in KEYS})


def load_preds(model: str, fold: str) -> dict[str, np.ndarray]:
    with np.load(path("processed") / "preds" / f"{model}_{fold}.npz") as f:
        return {k: f[k] for k in KEYS}


def fold_arrays(panel: Panel, fold: dict):
    """(actuals, RMSSE scale, revenue weights) for one fold, using training days only for the last two."""
    end = fold["train_end"]
    train = panel.sales[:, :end]
    actual = panel.sales[:, fold["test_start"] - 1 : fold["test_end"]]
    return actual, rmsse_scale(train), revenue_weights(train, panel.price[:, :end])


def score_fold(panel: Panel, fold: dict, preds: dict[str, np.ndarray]) -> dict[str, float]:
    actual, scale, weights = fold_arrays(panel, fold)
    return evaluate(actual, preds, scale, weights)
