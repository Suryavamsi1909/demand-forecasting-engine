import numpy as np
import pandas as pd
import pytest

from src.panel import Panel, price_matrix
from tests.synthetic import N_DAYS, write_synthetic


@pytest.fixture(scope="session")
def panel(tmp_path_factory) -> Panel:
    """A small synthetic panel (36 series). Not real data."""
    raw = tmp_path_factory.mktemp("raw")
    write_synthetic(raw)
    calendar = pd.read_csv(raw / "calendar.csv", parse_dates=["date"])
    calendar["d_num"] = calendar.d.str[2:].astype(int)
    wide = pd.read_csv(raw / "sales_train_evaluation.csv").sort_values(["store_id", "item_id"])
    wide = wide.reset_index(drop=True)
    series = wide[["item_id", "store_id", "dept_id"]]
    sales = wide[[f"d_{i}" for i in range(1, N_DAYS + 1)]].to_numpy(dtype=np.float32)
    prices = pd.read_csv(raw / "sell_prices.csv")
    return Panel(series, sales, price_matrix(series, prices, calendar), calendar)
