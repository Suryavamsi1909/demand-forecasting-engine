"""Exploratory Data Analysis (EDA): six figures and five findings, all logged to MLflow."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import path, setup_mlflow
from src.plots import BLUE, ORANGE, plt, save, update_readme

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def daily_totals(long: pd.DataFrame, calendar: pd.DataFrame) -> pd.DataFrame:
    """Units per store per day with calendar columns; Christmas (stores closed) removed."""
    daily = long.groupby(["store_id", "d_num"], observed=True).sales.sum().reset_index()
    daily = daily.merge(calendar, on="d_num", how="left")
    return daily[~((daily.date.dt.month == 12) & (daily.date.dt.day == 25))]


def zero_share_per_series(long: pd.DataFrame) -> pd.Series:
    """Share of zero-sales days per series, counted from the series' first sale."""
    keys = [long.store_id, long.item_id]
    started = long.sales.gt(0).groupby(keys, observed=True).cummax()
    active = long[started]
    return active.sales.eq(0).groupby([active.store_id, active.item_id], observed=True).mean()


def _bar(labels, values, title, name, ylabel="Average units per day (3 stores)"):
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(labels, values, color=BLUE, width=0.65)
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    return save(fig, name)


def run() -> None:
    import mlflow

    proc = path("processed")
    long = pd.read_parquet(proc / "sales_long.parquet")
    cal = pd.read_parquet(proc / "calendar.parquet")
    daily = daily_totals(long, cal)
    total = daily.groupby("d_num").agg(
        sales=("sales", "sum"), date=("date", "first"), weekday=("weekday", "first"),
        month=("month", "first"), event=("event_type_1", "first"),
    )

    # 1. Trend
    monthly = total.set_index("date").sales.resample("MS").mean().iloc[1:-1]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(monthly.index, monthly.values, color=BLUE, lw=2)
    ax.set_title("Daily FOODS demand over time (monthly average)")
    ax.set_ylabel("Average units per day (3 stores)")
    ax.set_ylim(0)
    save(fig, "eda_trend")

    # 2. Weekday, 3. Month
    wd = total.groupby("weekday").sales.mean().reindex(WEEKDAYS)
    _bar([d[:3] for d in WEEKDAYS], wd.values, "Demand by day of week", "eda_weekday")
    mo = total.groupby("month").sales.mean()
    labels = [pd.Timestamp(2000, m, 1).strftime("%b") for m in mo.index]
    _bar(labels, mo.values, "Demand by month", "eda_month")

    # 4. Events
    ev = total.assign(event=total.event.fillna("No event")).groupby("event").sales.agg(["mean", "count"])
    ev = ev.sort_values("mean", ascending=False)
    _bar([f"{i}\n({int(c)} days)" for i, c in zip(ev.index, ev["count"])], ev["mean"].values,
         "Demand on event days (Christmas excluded)", "eda_events")

    # 5. SNAP days per store
    snap = daily.groupby(["store_id", "snap_CA"], observed=True).sales.mean().unstack()
    x = np.arange(len(snap))
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(x - 0.19, snap[0], 0.36, color=BLUE, label="Non-SNAP day")
    ax.bar(x + 0.19, snap[1], 0.36, color=ORANGE, label="SNAP day")
    ax.set_xticks(x, snap.index.astype(str))
    ax.set_title("Demand on SNAP vs non-SNAP days", pad=24)
    ax.set_ylabel("Average units per day")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 0.99), ncols=2)
    save(fig, "eda_snap")

    # 6. Intermittency
    zs = zero_share_per_series(long)
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hist(zs.values * 100, bins=np.arange(0, 105, 5), color=BLUE, rwidth=0.92)
    ax.set_title("Intermittency: share of zero-sales days per series")
    ax.set_xlabel("Zero-sales days after first sale (%)")
    ax.set_ylabel("Number of item-store series")
    save(fig, "eda_intermittency")

    weekend = wd[["Saturday", "Sunday"]].mean() / wd.iloc[:5].mean() - 1
    snap_all = total.join(cal.set_index("d_num").snap_CA).groupby("snap_CA").sales.mean()
    snap_lift = snap_all[1] / snap_all[0] - 1
    base = ev.loc["No event", "mean"]
    event_mean = total[total.event.notna()].sales.mean()
    event_lift = event_mean / base - 1
    median_zero, majority_zero = zs.median(), (zs > 0.5).mean()
    month_range = mo.max() / mo.min() - 1
    metrics = {
        "weekend_vs_weekday_lift": weekend, "snap_day_lift": snap_lift, "event_day_lift": event_lift,
        "median_zero_share": median_zero, "series_over_half_zero_share": majority_zero,
        "peak_vs_low_month_lift": month_range,
    }

    top_month = pd.Timestamp(2000, int(mo.idxmax()), 1).strftime("%B")
    low_month = pd.Timestamp(2000, int(mo.idxmin()), 1).strftime("%B")
    findings = "\n".join(
        [
            "## Exploratory findings",
            "",
            f"- **Weekends drive demand:** average Saturday and Sunday sales are {weekend:+.1%} "
            "versus the Monday to Friday average.",
            "- **SNAP (Supplemental Nutrition Assistance Program) days:** FOODS demand is "
            f"{snap_lift:+.1%} versus non-SNAP days.",
            f"- **Event days:** average demand is {event_lift:+.1%} versus days with no event "
            "(Christmas excluded); event types differ, see the figure.",
            f"- **Season:** {top_month} is the strongest month and {low_month} the weakest, "
            f"a gap of {month_range:.1%} (all years pooled).",
            f"- **Intermittency:** the median series has no sales on {median_zero:.1%} of days after its "
            f"first sale, and {majority_zero:.1%} of series are zero on more than half of days.",
            "",
            "Figures: " + ", ".join(
                f"[{n}](reports/figures/eda_{n}.png)"
                for n in ["trend", "weekday", "month", "events", "snap", "intermittency"]
            ),
        ]
    )
    update_readme("eda", findings)

    setup_mlflow("eda")
    with mlflow.start_run(run_name="eda"):
        mlflow.log_metrics({k: float(v) for k, v in metrics.items()})
        mlflow.log_artifacts(str(path("figures")), "figures")
        mlflow.log_text(findings, "findings.md")
    print(findings)
