"""Series-by-day matrices built from the processed files: the shared in-memory view of the data."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.config import path


@dataclass
class Panel:
    series: pd.DataFrame     # one row per item-store: item_id, store_id, dept_id
    sales: np.ndarray        # (series, days) float32; column j is day d_{j+1}
    price: np.ndarray        # (series, calendar days) float32; NaN when not on sale
    calendar: pd.DataFrame   # one row per calendar day, in d_num order

    @property
    def n_days(self) -> int:
        return self.sales.shape[1]


def price_matrix(series: pd.DataFrame, prices: pd.DataFrame, calendar: pd.DataFrame) -> np.ndarray:
    """Expand weekly prices to one value per series per calendar day."""
    weekly = prices.pivot_table(index=["store_id", "item_id"], columns="wm_yr_wk", values="sell_price")
    index = pd.MultiIndex.from_frame(series[["store_id", "item_id"]])
    weekly = weekly.reindex(index=index, columns=pd.unique(calendar.wm_yr_wk))
    columns = weekly.columns.get_indexer(calendar.wm_yr_wk)
    return weekly.to_numpy(dtype=np.float32)[:, columns]


def load_panel() -> Panel:
    proc = path("processed")
    long = pd.read_parquet(proc / "sales_long.parquet")
    calendar = pd.read_parquet(proc / "calendar.parquet").sort_values("d_num").reset_index(drop=True)
    prices = pd.read_parquet(proc / "prices.parquet")
    n_days = int(long.d_num.max())
    # sales_long is sorted by series then day (see data.to_long)
    series = long.iloc[::n_days][["item_id", "store_id", "dept_id"]].astype(str).reset_index(drop=True)
    sales = long.sales.to_numpy(dtype=np.float32).reshape(len(series), n_days)
    return Panel(series, sales, price_matrix(series, prices, calendar), calendar)
