"""LightGBM point (Tweedie) and quantile models: light tuning on folds 1-2, then every fold."""
from __future__ import annotations

import itertools
import json
import time

import lightgbm as lgb
import numpy as np
import pandas as pd

from src.config import load_config, path, setup_mlflow
from src.features import CATEGORICAL_FEATURES, FEATURES, build_features
from src.forecasts import folds, save_preds, score_fold
from src.panel import Panel, load_panel


def sort_quantiles(q10, q50, q90):
    """Clip at zero and remove quantile crossing so that q10 <= q50 <= q90."""
    stacked = np.sort(np.clip(np.stack([q10, q50, q90]), 0, None), axis=0)
    return stacked[0], stacked[1], stacked[2]


class TrainingData:
    """Feature table for all modelling days, built once and sliced per fold."""

    def __init__(self, panel: Panel):
        cfg = load_config()
        start = cfg["forecast"]["train_start_day"]
        self.days = np.arange(start, panel.n_days + 1)
        self.X = build_features(panel, self.days)
        n = len(panel.series)
        self.day = np.tile(self.days, n)
        self.y = panel.sales[:, start - 1 :].ravel()
        started = np.maximum.accumulate(panel.sales > 0, axis=1)[:, start - 1 :].ravel()
        self.usable = started & self.X.price.notna().to_numpy()
        self.n_series = n

    def train_rows(self, train_end: int, sample: float = 1.0) -> np.ndarray:
        idx = np.flatnonzero(self.usable & (self.day <= train_end))
        if sample < 1.0:
            rng = np.random.default_rng(load_config()["seed"])
            idx = np.sort(rng.choice(idx, int(len(idx) * sample), replace=False))
        return idx

    def test_rows(self, fold: dict) -> np.ndarray:
        return np.flatnonzero((self.day >= fold["test_start"]) & (self.day <= fold["test_end"]))


def model_params(objective: str, tuned: dict, alpha: float | None = None) -> dict:
    cfg = load_config()
    params = dict(cfg["lightgbm"]["base_params"]) | tuned
    params |= {"objective": objective, "seed": cfg["seed"], "deterministic": True, "force_col_wise": True}
    if objective == "tweedie":
        params["tweedie_variance_power"] = cfg["lightgbm"]["tweedie_variance_power"]
    if objective == "quantile":
        params["alpha"] = alpha
    return params


def fit(data: TrainingData, rows: np.ndarray, params: dict) -> lgb.Booster:
    params = dict(params)
    rounds = params.pop("n_estimators")
    train = lgb.Dataset(
        data.X.iloc[rows], label=data.y[rows], categorical_feature=CATEGORICAL_FEATURES,
        free_raw_data=True,
    )
    return lgb.train(params, train, num_boost_round=rounds)


def predict(booster: lgb.Booster, data: TrainingData, fold: dict) -> np.ndarray:
    rows = data.test_rows(fold)
    horizon = fold["test_end"] - fold["test_start"] + 1
    return booster.predict(data.X.iloc[rows]).reshape(data.n_series, horizon)


def tune(panel: Panel, data: TrainingData) -> dict:
    import mlflow

    cfg = load_config()
    lcfg = cfg["lightgbm"]
    grid = lcfg["tuning_grid"]
    combos = [dict(zip(grid, values)) for values in itertools.product(*grid.values())]
    rng = np.random.default_rng(cfg["seed"])
    picks = rng.choice(len(combos), lcfg["tuning_trials"], replace=False)
    base = {k: lcfg["base_params"][k] for k in grid}
    tuning = [f for f in folds() if f["name"] in cfg["forecast"]["tuning_folds"]]
    sample = lcfg["tuning_row_sample"]

    results = []
    for trial, candidate in enumerate([base, *[combos[i] for i in picks]]):
        with mlflow.start_run(run_name=f"tune-{trial}"):
            mlflow.log_params(model_params("tweedie", candidate) | {"row_sample": sample})
            scores = []
            for fold in tuning:
                booster = fit(data, data.train_rows(fold["train_end"], sample),
                              model_params("tweedie", candidate))
                point = predict(booster, data, fold)
                preds = {k: point for k in ("point", "q10", "q50", "q90")}
                score = score_fold(panel, fold, preds)["wrmsse_subset"]
                mlflow.log_metric(f"wrmsse_subset_{fold['name']}", score)
                scores.append(score)
            mean = float(np.mean(scores))
            mlflow.log_metric("wrmsse_subset_tuning_mean", mean)
            results.append((mean, candidate))
            print(f"tune {trial} {candidate} -> {mean:.4f}", flush=True)
    best_score, best = min(results, key=lambda r: r[0])
    out = {"params": best, "tuning_wrmsse_subset": best_score}
    (path("processed") / "best_params.json").write_text(json.dumps(out, indent=2))
    return best


def model_specs() -> list[tuple[str, str, float | None]]:
    quantiles = load_config()["lightgbm"]["quantiles"]
    return [("point", "tweedie", None)] + [(f"q{int(a * 100)}", "quantile", a) for a in quantiles]


def run() -> None:
    import mlflow

    panel = load_panel()
    data = TrainingData(panel)
    setup_mlflow("lightgbm")
    best_file = path("processed") / "best_params.json"
    tuned = json.loads(best_file.read_text())["params"] if best_file.exists() else tune(panel, data)
    model_dir = path("artifacts") / "models"
    model_dir.mkdir(exist_ok=True)

    for fold in folds():
        rows = data.train_rows(fold["train_end"])
        with mlflow.start_run(run_name=f"lightgbm-{fold['name']}") as parent:
            mlflow.log_params({"model": "lightgbm", "fold": fold["name"], "train_end": fold["train_end"],
                               "train_start_day": int(data.days[0]), "train_rows": len(rows),
                               "features": ",".join(FEATURES), **{f"tuned_{k}": v for k, v in tuned.items()}})
            raw = {}
            for name, objective, alpha in model_specs():
                params = model_params(objective, tuned, alpha)
                start = time.time()
                booster = fit(data, rows, params)
                seconds = time.time() - start
                raw[name] = predict(booster, data, fold)
                file = model_dir / f"{fold['name']}_{name}.txt"
                booster.save_model(str(file))
                with mlflow.start_run(run_name=f"{name}-{fold['name']}", nested=True):
                    mlflow.log_params(params | {"fold": fold["name"]})
                    mlflow.log_metric("fit_seconds", seconds)
                    mlflow.log_artifact(str(file), "model")
                    importance = pd.DataFrame(
                        {"feature": FEATURES, "gain": booster.feature_importance("gain")}
                    )
                    mlflow.log_text(importance.to_csv(index=False), "feature_importance.csv")
                print(f"{fold['name']} {name} {seconds:.0f}s", flush=True)
            q10, q50, q90 = sort_quantiles(raw["q10"], raw["q50"], raw["q90"])
            preds = {"point": np.clip(raw["point"], 0, None), "q10": q10, "q50": q50, "q90": q90}
            save_preds("lightgbm", fold["name"], preds)
            scores = score_fold(panel, fold, preds)
            mlflow.log_metrics(scores)
            (path("processed") / f"run_{fold['name']}.txt").write_text(parent.info.run_id)
            print(fold["name"], " ".join(f"{k}={v:.4f}" for k, v in scores.items()), flush=True)
