"""SHAP (SHapley Additive exPlanations) for the Tweedie point model on the held-out fold."""
from __future__ import annotations

import lightgbm as lgb
import numpy as np
import pandas as pd

from src.config import load_config, path, setup_mlflow
from src.forecasts import folds
from src.panel import load_panel
from src.plots import plt, save, update_readme
from src.train import TrainingData


def run() -> None:
    import mlflow
    import shap

    cfg = load_config()
    fold = next(f for f in folds() if f["name"] == cfg["forecast"]["report_fold"])
    panel = load_panel()
    data = TrainingData(panel)
    booster = lgb.Booster(model_file=str(path("artifacts") / "models" / f"{fold['name']}_point.txt"))
    explainer = shap.TreeExplainer(booster)

    rows = data.test_rows(fold)
    rng = np.random.default_rng(cfg["seed"])
    sample = rng.choice(rows, min(cfg["explain"]["shap_sample_rows"], len(rows)), replace=False)
    X = data.X.iloc[sample]
    values = explainer.shap_values(X)
    importance = pd.Series(np.abs(values).mean(axis=0), index=X.columns).sort_values(ascending=False)

    shap.summary_plot(values, X, show=False, max_display=12, plot_size=(8, 5))
    plt.title("What drives the demand forecast (SHAP)")
    save(plt.gcf(), "shap_summary")

    totals = panel.sales[:, fold["test_start"] - 1 : fold["test_end"]].sum(axis=1)
    picks = {"high_volume": int(np.argmax(totals)),
             "slow_moving": int(np.argsort(totals)[len(totals) // 5])}
    horizon = fold["test_end"] - fold["test_start"] + 1
    notes = []
    for name, series in picks.items():
        row = rows[series * horizon + 5]
        one = data.X.iloc[[row]]
        contrib = explainer(one)
        shap.plots.waterfall(contrib[0], max_display=9, show=False)
        info = panel.series.iloc[series]
        plt.title(f"{info.item_id} at {info.store_id}, day d_{data.day[row]} (log scale)")
        fig = plt.gcf()
        fig.set_size_inches(9, 5)
        save(fig, f"shap_{name}")
        top = pd.Series(contrib.values[0], index=one.columns)
        top = top.reindex(top.abs().sort_values(ascending=False).index).head(3)
        notes.append(f"- {info.item_id} at {info.store_id} ({name.replace('_', ' ')}): largest drivers are "
                     + ", ".join(f"{f} ({v:+.2f})" for f, v in top.items()) + ".")

    share = importance / importance.sum()
    top5 = ", ".join(f"{f} ({v:.0%})" for f, v in share.head(5).items())
    history = share[[f for f in share.index if f.startswith(("lag_", "roll_"))]].sum()
    body = "\n".join([
        "## Explainability", "",
        "SHAP (SHapley Additive exPlanations) values are on the log scale of the Tweedie point model.", "",
        f"- Top features by share of mean absolute SHAP value: {top5}.",
        f"- Past-sales features (lags and rolling statistics) account for {history:.0%} of the total. This "
        "makes business sense: an item's recent selling rate is the natural starting point.",
        "- Calendar, SNAP (Supplemental Nutrition Assistance Program) and price features adjust that base "
        "rate. SHAP describes what the model uses, not cause and effect.",
        *notes, "",
        "![SHAP summary](reports/figures/shap_summary.png)", "",
        "Single-series examples: [high volume](reports/figures/shap_high_volume.png), "
        "[slow moving](reports/figures/shap_slow_moving.png).",
    ])
    (path("reports") / "explainability.md").write_text(body + "\n", encoding="utf-8")
    update_readme("explain", body)
    results = path("reports") / "results"
    share.rename("share").rename_axis("feature").to_csv(results / "shap_importance.csv")

    setup_mlflow("explain")
    with mlflow.start_run(run_name="shap"):
        mlflow.log_metrics({f"shap_share_{f}": float(v) for f, v in share.items()})
        mlflow.log_artifact(str(path("reports") / "explainability.md"))
    print(body)
