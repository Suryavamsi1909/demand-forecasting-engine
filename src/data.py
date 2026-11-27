"""Load the raw M5 files, subset to scope, reshape wide to long, load PostgreSQL, check quality."""
from __future__ import annotations

import io

import numpy as np
import pandas as pd

from src.config import ROOT, db_url, load_config, path

ID_COLS = ["item_id", "dept_id", "cat_id", "store_id", "state_id"]


def read_raw() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    raw = path("raw")
    scope = load_config()["scope"]
    calendar = pd.read_csv(raw / "calendar.csv", parse_dates=["date"])
    sales = pd.read_csv(raw / "sales_train_evaluation.csv")
    sales = sales[
        (sales.state_id == scope["state"])
        & sales.store_id.isin(scope["stores"])
        & (sales.cat_id == scope["category"])
    ].reset_index(drop=True)
    prices = pd.read_csv(raw / "sell_prices.csv")
    prices = prices[prices.store_id.isin(scope["stores"]) & prices.item_id.isin(set(sales.item_id))]
    return calendar, sales, prices.reset_index(drop=True)


def to_long(sales_wide: pd.DataFrame) -> pd.DataFrame:
    """One row per series per day, sorted by series then day."""
    day_cols = sorted((c for c in sales_wide.columns if c.startswith("d_")), key=lambda c: int(c[2:]))
    wide = sales_wide.sort_values(["store_id", "item_id"]).reset_index(drop=True)
    n, t = len(wide), len(day_cols)
    idx = np.repeat(np.arange(n), t)
    out = {c: pd.Categorical(wide[c]).take(idx) for c in ID_COLS}
    out["d_num"] = np.tile(np.array([int(c[2:]) for c in day_cols], dtype=np.int16), n)
    out["sales"] = wide[day_cols].to_numpy(dtype=np.int16).ravel()
    return pd.DataFrame(out)


def build_processed(calendar: pd.DataFrame, sales: pd.DataFrame, prices: pd.DataFrame) -> pd.DataFrame:
    out = path("processed")
    long = to_long(sales)
    cal = calendar.assign(d_num=calendar.d.str[2:].astype(np.int16))
    long.to_parquet(out / "sales_long.parquet", index=False)
    cal.to_parquet(out / "calendar.parquet", index=False)
    prices.to_parquet(out / "prices.parquet", index=False)
    return long


def _copy(cur, table: str, df: pd.DataFrame, chunk: int = 500_000) -> None:
    cols = ",".join(df.columns)
    with cur.copy(f"COPY {table} ({cols}) FROM STDIN WITH (FORMAT csv)") as copy:
        for start in range(0, len(df), chunk):
            buf = io.StringIO()
            df.iloc[start : start + chunk].to_csv(buf, index=False, header=False)
            copy.write(buf.getvalue())


def load_postgres(calendar: pd.DataFrame, long: pd.DataFrame, prices: pd.DataFrame) -> dict:
    import psycopg

    cal = calendar[
        ["date", "wm_yr_wk", "weekday", "wday", "month", "year", "d", "event_name_1", "event_type_1",
         "event_name_2", "event_type_2", "snap_CA", "snap_TX", "snap_WI"]
    ].rename(columns=str.lower)
    url = db_url().replace("postgresql+psycopg://", "postgresql://")
    with psycopg.connect(url) as conn, conn.cursor() as cur:
        cur.execute((ROOT / "sql/schema.sql").read_text())
        _copy(cur, "calendar", cal)
        _copy(cur, "sell_prices", prices[["store_id", "item_id", "wm_yr_wk", "sell_price"]])
        _copy(cur, "sales_long", long)
        cur.execute((ROOT / "sql/load.sql").read_text())
        cur.execute((ROOT / "sql/views.sql").read_text())
        counts = {}
        for name in ["calendar", "v_subset_sales", "v_weekly_price", "v_item_store_daily"]:
            counts[name] = cur.execute(f"SELECT count(*) FROM {name}").fetchone()[0]
        counts["sales_units_db"] = cur.execute("SELECT sum(sales) FROM v_subset_sales").fetchone()[0]
    return counts


def check_acceptance(calendar, sales, prices, counts: dict) -> list[tuple[str, int, int]]:
    """Return (check name, expected from raw files, actual in database); raise on mismatch."""
    day_cols = [c for c in sales.columns if c.startswith("d_")]
    span = (calendar.date.max() - calendar.date.min()).days + 1
    n_rows = len(sales) * len(day_cols)
    checks = [
        ("calendar rows (no missing days)", span, counts["calendar"]),
        ("subset sales rows (series x days)", n_rows, counts["v_subset_sales"]),
        ("subset price rows", len(prices), counts["v_weekly_price"]),
        ("daily view rows", n_rows, counts["v_item_store_daily"]),
        ("subset units sold", int(sales[day_cols].to_numpy().sum()), int(counts["sales_units_db"])),
    ]
    failed = [c for c in checks if c[1] != c[2]]
    if failed:
        raise AssertionError(f"Data acceptance failed: {failed}")
    return checks


def quality_report(calendar, sales, prices, long, checks) -> None:
    day_cols = [c for c in sales.columns if c.startswith("d_")]
    values = sales[day_cols].to_numpy()
    zero_share = (values == 0).mean()
    started = np.maximum.accumulate(values > 0, axis=1)
    zero_after_launch = ((values == 0) & started).sum() / started.sum()

    weeks = calendar.assign(d_num=calendar.d.str[2:].astype(int))
    weeks = weeks[weeks.d_num <= len(day_cols)][["d_num", "wm_yr_wk"]]
    merged = long[["store_id", "item_id", "d_num", "sales"]].astype({"store_id": str, "item_id": str})
    merged = merged.merge(weeks, on="d_num").merge(prices, on=["store_id", "item_id", "wm_yr_wk"], how="left")
    missing = merged.sell_price.isna()
    missing_with_sales = int((missing & (merged.sales > 0)).sum())

    p = prices.sort_values(["store_id", "item_id", "wm_yr_wk"])
    changed = p.groupby(["store_id", "item_id"]).sell_price.diff().fillna(0).ne(0)
    per_series = changed.groupby([p.store_id, p.item_id]).sum()

    lines = [
        "# Data quality note",
        "",
        "Scope: California (CA) stores CA_1, CA_2, CA_3, category FOODS. "
        "Generated by `python -m src.pipeline data`.",
        "",
        "## Acceptance checks (raw files vs PostgreSQL)",
        "",
        "| Check | Expected | Database |",
        "|---|---:|---:|",
        *[f"| {n} | {e:,} | {a:,} |" for n, e, a in checks],
        "",
        "## Shape",
        "",
        f"- Item-store series: {len(sales):,}",
        f"- Days of sales: {len(day_cols):,} (d_1 to d_{len(day_cols)})",
        f"- Calendar: {calendar.date.min().date()} to {calendar.date.max().date()}",
        "",
        "## Zeros",
        "",
        f"- Share of zero-sales series-days: {zero_share:.1%}",
        f"- Share of zeros after each series' first sale: {zero_after_launch:.1%}",
        "- Zeros may reflect no demand or a stockout; the data cannot separate the two.",
        "",
        "## Missing prices",
        "",
        f"- Series-days with no weekly price: {missing.sum():,} ({missing.mean():.1%}).",
        f"- Series-days with sales but no price: {missing_with_sales:,}",
        "",
        "## Price changes",
        "",
        f"- Series with at least one price change: {(per_series > 0).mean():.1%}",
        f"- Median number of weekly price changes per series: {per_series.median():.0f}",
        f"- Price range: {prices.sell_price.min():.2f} to {prices.sell_price.max():.2f}",
        "",
    ]
    (path("reports") / "data_quality.md").write_text("\n".join(lines), encoding="utf-8")


def run() -> None:
    calendar, sales, prices = read_raw()
    long = build_processed(calendar, sales, prices)
    counts = load_postgres(calendar, long, prices)
    checks = check_acceptance(calendar, sales, prices, counts)
    quality_report(calendar, sales, prices, long, checks)
    print("data stage done:", counts)
