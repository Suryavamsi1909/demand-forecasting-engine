"""Small synthetic M5-shaped files, so code can be tested without Kaggle data. Not real data."""
from pathlib import Path

import numpy as np
import pandas as pd

N_DAYS = 1941
N_CALENDAR = 1969


def write_synthetic(raw: Path, n_items: int = 12, seed: int = 42) -> None:
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2011-01-29", periods=N_CALENDAR)
    week = np.arange(N_CALENDAR) // 7
    calendar = pd.DataFrame(
        {
            "date": dates, "wm_yr_wk": 11101 + week, "weekday": dates.day_name(),
            "wday": (dates.day_of_week + 2) % 7 + 1, "month": dates.month, "year": dates.year,
            "d": [f"d_{i}" for i in range(1, N_CALENDAR + 1)],
            "event_name_1": np.where(np.arange(N_CALENDAR) % 50 == 0, "TestEvent", None),
            "event_type_1": np.where(np.arange(N_CALENDAR) % 50 == 0, "Cultural", None),
            "event_name_2": None, "event_type_2": None,
            "snap_CA": (dates.day <= 10).astype(int), "snap_TX": 0, "snap_WI": 0,
        }
    )
    rows, prices = [], []
    for store in ["CA_1", "CA_2", "CA_3"]:
        for i in range(n_items):
            dept = f"FOODS_{i % 3 + 1}"
            item = f"{dept}_{i:03d}"
            lam = rng.gamma(1.2, 2.0) * (1 + 0.3 * (dates[:N_DAYS].day_of_week >= 5))
            sales = rng.poisson(lam)
            start = int(rng.integers(0, 200))
            sales[:start] = 0
            rows.append([f"{item}_{store}_evaluation", item, dept, "FOODS", store, "CA", *sales])
            base = round(float(rng.uniform(1, 8)), 2)
            for w in range(start // 7, week.max() + 1):
                prices.append((store, item, 11101 + w, round(base * (0.9 if w % 20 == 0 else 1.0), 2)))
    cols = ["id", "item_id", "dept_id", "cat_id", "store_id", "state_id"]
    cols += [f"d_{i}" for i in range(1, N_DAYS + 1)]
    raw.mkdir(parents=True, exist_ok=True)
    calendar.to_csv(raw / "calendar.csv", index=False)
    pd.DataFrame(rows, columns=cols).to_csv(raw / "sales_train_evaluation.csv", index=False)
    pd.DataFrame(prices, columns=["store_id", "item_id", "wm_yr_wk", "sell_price"]).to_csv(
        raw / "sell_prices.csv", index=False
    )
