import pandas as pd

from src.data import to_long


def test_to_long_keeps_every_series_day_and_value():
    wide = pd.DataFrame(
        {
            "item_id": ["FOODS_B", "FOODS_A"], "dept_id": ["FOODS_1"] * 2, "cat_id": ["FOODS"] * 2,
            "store_id": ["CA_1"] * 2, "state_id": ["CA"] * 2,
            "d_1": [1, 4], "d_2": [2, 5], "d_10": [3, 6],
        }
    )
    long = to_long(wide)
    assert len(long) == 6
    a = long[long.item_id == "FOODS_A"]
    assert a.d_num.tolist() == [1, 2, 10]
    assert a.sales.tolist() == [4, 5, 6]
