"""Score every model on every fold, break errors down, and write reports/metrics.md."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import load_config, path, setup_mlflow
from src.forecasts import fold_arrays, folds, load_preds
from src.metrics import evaluate
from src.panel import Panel, load_panel
from src.plots import update_readme

MODELS = {"seasonal_naive": "Seasonal naive", "ets": "ETS", "lightgbm": "LightGBM"}
COLS = {"wrmsse_subset": "Weighted RMSSE (subset)", "rmsse_mean": "Mean RMSSE",
        "pinball_q10": "Pinball 0.1", "pinball_q50": "Pinball 0.5", "pinball_q90": "Pinball 0.9",
        "coverage_80": "80% interval coverage"}


def intermittency_bucket(sales: np.ndarray) -> np.ndarray:
    """Bucket each series by its zero-sales share after first sale, using training days only."""
    started = np.maximum.accumulate(sales > 0, axis=1)
    share = ((sales == 0) & started).sum(axis=1) / np.maximum(started.sum(axis=1), 1)
    return np.select([share < 0.3, share <= 0.6], ["low (<30% zeros)", "medium (30-60%)"], "high (>60%)")


def score_all(panel: Panel) -> tuple[pd.DataFrame, pd.DataFrame]:
    overall, breakdown = [], []
    for fold in folds():
        actual, scale, weights = fold_arrays(panel, fold)
        groups = {
            "department": panel.series.dept_id.to_numpy(),
            "store": panel.series.store_id.to_numpy(),
            "intermittency": intermittency_bucket(panel.sales[:, : fold["train_end"]]),
        }
        for model in MODELS:
            preds = load_preds(model, fold["name"])
            overall.append({"model": model, "fold": fold["name"],
                            **evaluate(actual, preds, scale, weights)})
            for dim, labels in groups.items():
                for label in np.unique(labels):
                    mask = labels == label
                    breakdown.append({"model": model, "fold": fold["name"], "dimension": dim,
                                      "group": label, "series": int(mask.sum()),
                                      **evaluate(actual, preds, scale, weights, mask)})
    return pd.DataFrame(overall), pd.DataFrame(breakdown)


def md_table(df: pd.DataFrame) -> str:
    def fmt(v):
        return f"{v:.4f}" if isinstance(v, float) else str(v)

    head = "| " + " | ".join(df.columns) + " |"
    sep = "|" + "---|" * len(df.columns)
    return "\n".join([head, sep, *["| " + " | ".join(map(fmt, r)) + " |" for r in df.itertuples(index=False)]])


def losses(table: pd.DataFrame, keys: list[str]) -> list[str]:
    """Places where LightGBM is worse than the best baseline (lower is better)."""
    out = []
    metrics = ["wrmsse_subset", "rmsse_mean", "pinball_q10", "pinball_q50", "pinball_q90"]
    for key, g in table.groupby(keys, sort=False):
        g = g.set_index("model")
        for m in metrics:
            best = g.drop("lightgbm")[m].min()
            if g.loc["lightgbm", m] > best:
                name = " / ".join(map(str, key))
                out.append(f"- {name}: {COLS[m]} {g.loc['lightgbm', m]:.4f} vs best baseline {best:.4f}")
    return out


def run() -> None:
    import mlflow

    panel = load_panel()
    overall, breakdown = score_all(panel)
    results = path("reports") / "results"
    results.mkdir(exist_ok=True)
    overall.to_csv(results / "metrics_by_fold.csv", index=False)
    breakdown.to_csv(results / "metrics_breakdown.csv", index=False)

    def pretty(df, first):
        out = df[[*first, *COLS]].copy()
        if "model" in first:
            out["model"] = out["model"].map(MODELS)
        return md_table(out.rename(columns=COLS | {c: c.capitalize() for c in first}))

    avg = overall.groupby("model", sort=False)[list(COLS)].mean().reset_index()
    report_fold = load_config()["forecast"]["report_fold"]
    final = breakdown[breakdown.fold == report_fold]
    lost = losses(overall, ["fold"]) + losses(final, ["dimension", "group"])
    lines = [
        "# Evaluation metrics", "",
        "RMSSE (Root Mean Squared Scaled Error) is computed per item-store series; the weighted value uses "
        "revenue weights from the last 28 training days. It is a **subset version** of the M5 WRMSSE "
        "(Weighted RMSSE) and is **not comparable** to the official leaderboard. ETS means Error, Trend, "
        "Seasonality. Lower is better except coverage (target about 80%).", "",
        f"Tuning used fold1 and fold2; **{report_fold} was kept out of tuning**. Baseline intervals assume "
        "normally distributed errors.", "",
        f"## Held-out fold ({report_fold})", "", pretty(overall[overall.fold == report_fold], ["model"]), "",
        "## Average of 3 folds", "", pretty(avg, ["model"]), "",
        "## Every fold", "", pretty(overall, ["fold", "model"]), "",
    ]
    for dim in ["department", "store", "intermittency"]:
        lines += [f"## By {dim} ({report_fold})", "",
                  pretty(final[final.dimension == dim], ["group", "model"]), ""]
    lines += ["## Where LightGBM does not beat the best baseline", "",
              *(lost or ["- No case found on the folds and groups above."]), ""]
    (path("reports") / "metrics.md").write_text("\n".join(lines), encoding="utf-8")

    held = overall[overall.fold == report_fold].set_index("model")
    verdict = []
    for metric, label in COLS.items():
        if metric == "coverage_80":
            continue
        best = held.drop("lightgbm")[metric].idxmin()
        mine, theirs = held.loc["lightgbm", metric], held.loc[best, metric]
        word = "better" if mine < theirs else "worse"
        verdict.append(f"- {label}: LightGBM is {word} than the best baseline ({MODELS[best]}), "
                       f"{mine:.4f} vs {theirs:.4f}.")
    update_readme("results", "\n".join([
        "## Forecast results", "",
        f"Held-out fold ({report_fold}), logged in MLflow. Subset metric, not leaderboard-comparable. "
        "Full tables: [reports/metrics.md](reports/metrics.md).", "",
        pretty(overall[overall.fold == report_fold], ["model"]), "",
        *verdict, "",
        f"LightGBM is worse than the best baseline in {len(lost)} fold, group and metric combinations; "
        "each one is listed in the metrics report.",
    ]))

    setup_mlflow("evaluation")
    with mlflow.start_run(run_name="evaluation"):
        for row in overall.itertuples():
            for m in COLS:
                mlflow.log_metric(f"{row.model}_{row.fold}_{m}", getattr(row, m))
        mlflow.log_artifact(str(path("reports") / "metrics.md"))
        mlflow.log_artifacts(str(results), "results")
    print(pretty(overall[overall.fold == report_fold], ["model"]))
    print("losses:", len(lost))
