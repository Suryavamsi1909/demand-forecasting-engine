"""Periodic-review order-up-to policies and a daily cost simulation under ASSUMED costs."""
from __future__ import annotations

from statistics import NormalDist

import numpy as np
import pandas as pd

from src.config import load_config, path, setup_mlflow
from src.forecasts import folds, load_preds
from src.panel import load_panel

Z_80_WIDTH = 2 * NormalDist().inv_cdf(0.9)  # width of a 10-90 interval in standard deviations


def level_naive(point: np.ndarray, safety_factor: float) -> np.ndarray:
    """Policy A: forecast demand over the protection interval times (1 + safety factor)."""
    return np.ceil(point.sum(axis=1) * (1 + safety_factor))


def level_quantile(point: np.ndarray, q10: np.ndarray, q90: np.ndarray, service: float) -> np.ndarray:
    """Policy B: the `service` quantile of total demand over the protection interval.

    Assumes independent days: mean = sum of daily means; variance = sum of daily variances, each
    standard deviation taken from the 10-90 interval width.
    """
    sd = np.sqrt((((q90 - q10) / Z_80_WIDTH) ** 2).sum(axis=1))
    return np.ceil(np.clip(point.sum(axis=1) + NormalDist().inv_cdf(service) * sd, 0, None))


def simulate(demand: np.ndarray, levels: dict[int, np.ndarray], start_stock: np.ndarray,
             lead_time: int) -> dict[str, np.ndarray]:
    """demand: (series, days). levels: review day index -> order-up-to level. Unmet demand is lost."""
    n, horizon = demand.shape
    stock = start_stock.astype(float).copy()
    arrivals = np.zeros((n, horizon + lead_time))
    out = {k: np.zeros((n, horizon)) for k in ("sold", "lost", "on_hand")}
    for t in range(horizon):
        stock += arrivals[:, t]
        if t in levels:
            on_order = arrivals[:, t + 1 :].sum(axis=1)
            arrivals[:, t + lead_time] += np.clip(levels[t] - stock - on_order, 0, None)
        sold = np.minimum(stock, demand[:, t])
        stock -= sold
        out["sold"][:, t], out["lost"][:, t], out["on_hand"][:, t] = sold, demand[:, t] - sold, stock
    return out


def summarise(sim: dict, price: np.ndarray, holding_pct: float, margin_pct: float) -> dict[str, float]:
    holding = float((sim["on_hand"] * price * holding_pct).sum())
    lost = float((sim["lost"] * price * margin_pct).sum())
    demand = sim["sold"].sum() + sim["lost"].sum()
    return {
        "total_cost": holding + lost, "holding_cost": holding, "lost_sale_cost": lost,
        "fill_rate": float(sim["sold"].sum() / demand),
        "stockout_rate": float((sim["lost"] > 0).mean()),
        "avg_inventory_units": float(sim["on_hand"].mean()),
    }


def run() -> None:
    import mlflow

    from src.evaluate import md_table
    from src.plots import BLUE, ORANGE, plt, save, update_readme

    cfg = load_config()
    inv = cfg["inventory"]
    fold = next(f for f in folds() if f["name"] == cfg["forecast"]["report_fold"])
    panel = load_panel()
    window = slice(fold["test_start"] - 1, fold["test_end"])
    demand = panel.sales[:, window].astype(float)
    price = pd.DataFrame(panel.price[:, : fold["test_end"]].T).ffill().to_numpy().T[:, window]
    price = np.nan_to_num(price)
    naive = load_preds("seasonal_naive", fold["name"])
    model = load_preds("lightgbm", fold["name"])
    lead, review = inv["lead_time_days"], inv["review_period_days"]
    cover = lead + review
    horizon = demand.shape[1]
    # Only orders that can arrive inside the simulated window matter.
    days = [t for t in range(0, horizon - lead, review)]
    assert days[-1] + cover <= horizon, "forecast horizon too short for the protection interval"

    levels_a = {t: level_naive(naive["point"][:, t : t + cover], inv["policy_a_safety_factor"]) for t in days}
    policies = {"A: seasonal naive": levels_a}
    for p in inv["policy_b_levels"]:
        policies[f"B: model {int(p * 100)}th"] = {
            t: level_quantile(*(model[k][:, t : t + cover] for k in ("point", "q10", "q90")), p)
            for t in days
        }
    start = levels_a[0]  # same starting stock for every policy
    sims = {name: simulate(demand, lv, start, lead) for name, lv in policies.items()}

    base = (inv["holding_cost_pct_per_day"], inv["margin_pct"])
    table = pd.DataFrame([{"policy": n, **summarise(s, price, *base)} for n, s in sims.items()])
    cost_a = table.total_cost.iloc[0]
    table["cost_vs_A_pct"] = (table.total_cost / cost_a - 1) * 100

    grid = []
    for h in inv["sensitivity"]["holding_cost_pct_per_day"]:
        for m in inv["sensitivity"]["margin_pct"]:
            a = summarise(sims["A: seasonal naive"], price, h, m)["total_cost"]
            for name, s in sims.items():
                total = summarise(s, price, h, m)["total_cost"]
                grid.append({"holding_pct_per_day": h, "margin_pct": m, "policy": name,
                             "total_cost": total, "cost_vs_A_pct": (total / a - 1) * 100})
    grid = pd.DataFrame(grid)

    # How much does the comparison depend on the baseline's assumed safety factor?
    headline_cost = table.set_index("policy").total_cost[f"B: model {int(inv['policy_b_headline'] * 100)}th"]
    checks = []
    for factor in inv["policy_a_factor_check"]:
        lv = {t: level_naive(naive["point"][:, t : t + cover], factor) for t in days}
        s = summarise(simulate(demand, lv, start, lead), price, *base)
        checks.append({"safety_factor": factor, "policy_a_cost": s["total_cost"],
                       "policy_a_fill_rate": s["fill_rate"],
                       "model_cost_vs_A_pct": (headline_cost / s["total_cost"] - 1) * 100})
    checks = pd.DataFrame(checks)

    results = path("reports") / "results"
    results.mkdir(exist_ok=True)
    checks.to_csv(results / "inventory_baseline_check.csv", index=False)
    table.to_csv(results / "inventory_policies.csv", index=False)
    grid.to_csv(results / "inventory_sensitivity.csv", index=False)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    b = table.iloc[1:]
    ax.plot(b.fill_rate * 100, b.total_cost, "-o", color=BLUE, lw=2, label="Policy B (model quantiles)")
    ax.plot(table.fill_rate.iloc[0] * 100, cost_a, "s", color=ORANGE, ms=9, label="Policy A (seasonal naive)")
    for r in table.itertuples():
        ax.annotate(r.policy.split(": ")[1], (r.fill_rate * 100, r.total_cost), xytext=(6, 6),
                    textcoords="offset points", fontsize=9)
    ax.set_title("Simulated cost vs service level (assumed costs)")
    ax.set_xlabel("Fill rate (%)")
    ax.set_ylabel("Simulated total cost")
    ax.legend()
    save(fig, "inventory_cost_vs_service")

    headline = f"B: model {int(inv['policy_b_headline'] * 100)}th"
    h = table.set_index("policy").loc[headline]
    gap = (h.fill_rate - table.fill_rate.iloc[0]) * 100
    direction = "lower" if h.cost_vs_A_pct < 0 else "higher"
    sentence = (
        f"**Simulated under stated assumptions:** inventory cost with the model's "
        f"{int(inv['policy_b_headline'] * 100)}th percentile policy was {abs(h.cost_vs_A_pct):.1f}% "
        f"{direction} than the seasonal-naive policy, with a fill rate of {h.fill_rate:.1%} versus "
        f"{table.fill_rate.iloc[0]:.1%} ({gap:+.1f} percentage points)."
    )
    head = grid[grid.policy == headline]
    wins = int((head.cost_vs_A_pct < 0).sum())
    sens = (f"Sensitivity: the headline policy was cheaper than Policy A in {wins} of {len(head)} cost "
            f"settings (change ranged from {head.cost_vs_A_pct.min():+.1f}% to "
            f"{head.cost_vs_A_pct.max():+.1f}%).")
    assumptions = (
        f"Assumptions (not real cost data): lead time {lead} days, review every {review} days, holding cost "
        f"{base[0]:.2%} of price per unit per day, lost-sale cost {base[1]:.0%} of price, Policy A safety "
        f"factor {inv['policy_a_safety_factor']}, starting stock equal to Policy A's first order-up-to level, "
        "nothing on order at the start, unmet demand lost, days independent when combining daily quantiles. "
        "Historical sales are censored by past stockouts."
    )
    body = "\n".join([
        "## Inventory simulation", "", sentence, "", md_table(table), "", sens, "", assumptions, "",
        "**Baseline fairness check:** the gap depends on the safety factor assumed for Policy A (same starting "
        "stock in each row):", "", md_table(checks), "",
        "![Cost versus service level](reports/figures/inventory_cost_vs_service.png)",
    ])
    (path("reports") / "inventory.md").write_text(
        body + "\n\n## Sensitivity grid\n\n" + md_table(grid) + "\n", encoding="utf-8")
    narrow = -checks.model_cost_vs_A_pct.max()
    if narrow > 0:
        sentence += f" Against stronger baseline safety factors the saving was at least {narrow:.1f}%."
    else:
        sentence += " Some stronger baseline safety factors erase this saving."
    (results / "headline.txt").write_text(sentence.replace("**", ""), encoding="utf-8")
    update_readme("inventory", body)
    update_readme("headline", sentence)

    setup_mlflow("inventory")
    with mlflow.start_run(run_name="inventory"):
        mlflow.log_params({k: v for k, v in inv.items() if k != "sensitivity"})
        for r in table.itertuples():
            key = r.policy.replace(": ", "_").replace(" ", "_")
            for m in ("total_cost", "fill_rate", "stockout_rate", "avg_inventory_units", "cost_vs_A_pct"):
                mlflow.log_metric(f"{key}_{m}", getattr(r, m))
        for r in checks.itertuples():
            mlflow.log_metric(f"A_factor_{r.safety_factor}_model_vs_A_pct", r.model_cost_vs_A_pct)
            mlflow.log_metric(f"A_factor_{r.safety_factor}_fill_rate", r.policy_a_fill_rate)
        mlflow.log_artifact(str(path("reports") / "inventory.md"))
        mlflow.log_artifacts(str(results), "results")
    print(sentence, sens, sep="\n")
    print(md_table(table))
