"""Build the versioned API model bundle and the Power BI CSV files (both gitignored)."""
from __future__ import annotations

import json
import shutil
import subprocess

import numpy as np
import pandas as pd

from src.config import ROOT, config_hash, load_config, path
from src.features import FEATURES, category_levels
from src.forecasts import folds, load_preds
from src.panel import load_panel


def write_bundle(panel, fold: dict, bundle, model_files: dict, extra: dict) -> None:
    """Everything the stateless API needs. The model only saw data up to fold['train_end']."""
    cfg = load_config()
    bundle.mkdir(parents=True, exist_ok=True)
    for name, file in model_files.items():
        shutil.copy(file, bundle / f"{name}.txt")
    first_day = max(1, fold["train_end"] - cfg["api"]["snapshot_days"] + 1)
    np.savez_compressed(bundle / "snapshot.npz", sales=panel.sales[:, first_day - 1 :], price=panel.price)
    panel.series.to_csv(bundle / "series.csv", index=False)
    panel.calendar.to_parquet(bundle / "calendar.parquet", index=False)
    manifest = {
        "model_version": cfg["api"]["model_version"], "train_end_day": fold["train_end"],
        "first_snapshot_day": first_day, "last_day": panel.n_days, "features": FEATURES,
        "levels": category_levels(panel.series), "config_hash": config_hash(), **extra,
    }
    (bundle / "manifest.json").write_text(json.dumps(manifest, indent=2))


def results_json() -> dict:
    results = path("reports") / "results"
    files = {"metrics": "metrics_by_fold", "breakdown": "metrics_breakdown",
             "policies": "inventory_policies", "sensitivity": "inventory_sensitivity",
             "shap": "shap_importance"}
    out = {k: json.loads(pd.read_csv(results / f"{v}.csv").to_json(orient="records"))
           for k, v in files.items() if (results / f"{v}.csv").exists()}
    headline = results / "headline.txt"
    out["headline"] = headline.read_text(encoding="utf-8") if headline.exists() else ""
    out["report_fold"] = load_config()["forecast"]["report_fold"]
    return out


def powerbi(panel, fold: dict) -> None:
    out = path("powerbi")
    preds = load_preds("lightgbm", fold["name"])
    horizon = preds["point"].shape[1]
    start = fold["test_start"]
    frame = panel.series.loc[panel.series.index.repeat(horizon)].reset_index(drop=True)
    frame["date"] = np.tile(panel.calendar.date.iloc[start - 1 : start - 1 + horizon], len(panel.series))
    frame["actual"] = panel.sales[:, start - 1 : start - 1 + horizon].ravel()
    for key, value in preds.items():
        frame[key] = value.ravel().round(3)
    frame.to_csv(out / "forecast_vs_actual.csv", index=False)
    results = path("reports") / "results"
    for name in ["metrics_breakdown", "metrics_by_fold", "inventory_policies", "inventory_sensitivity"]:
        shutil.copy(results / f"{name}.csv", out / f"{name}.csv")


def run() -> None:
    cfg = load_config()
    fold = next(f for f in folds() if f["name"] == cfg["forecast"]["report_fold"])
    panel = load_panel()
    models = path("artifacts") / "models"
    bundle = path("artifacts") / f"model-{cfg['api']['model_version']}"
    git = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                         check=False)
    run_file = path("processed") / f"run_{fold['name']}.txt"
    write_bundle(
        panel, fold, bundle,
        {n: models / f"{fold['name']}_{n}.txt" for n in ("point", "q10", "q50", "q90")},
        {"git_sha": git.stdout.strip(), "mlflow_run_id": run_file.read_text().strip()},
    )
    (bundle / "results.json").write_text(json.dumps(results_json()), encoding="utf-8")
    figures = bundle / "figures"
    figures.mkdir(exist_ok=True)
    for file in path("figures").glob("*.png"):
        shutil.copy(file, figures / file.name)
    powerbi(panel, fold)
    print("bundle written to", bundle)
