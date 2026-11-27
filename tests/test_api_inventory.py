import lightgbm as lgb
import numpy as np
import pytest
from fastapi.testclient import TestClient

from src.api import create_app
from src.export import write_bundle
from src.features import build_features
from src.inventory import level_quantile, simulate, summarise


def test_simulation_conserves_demand_and_respects_lead_time():
    demand = np.full((1, 10), 2.0)
    sim = simulate(demand, {0: np.array([10.0])}, np.array([3.0]), lead_time=3)
    assert sim["sold"][0, :3].tolist() == [2, 1, 0]  # order has not arrived yet
    assert sim["sold"][0, 3] == 2
    np.testing.assert_array_equal(sim["sold"] + sim["lost"], demand)
    cost = summarise(sim, np.ones((1, 10)), 0.1, 0.5)
    assert cost["total_cost"] == pytest.approx(cost["holding_cost"] + cost["lost_sale_cost"])


def test_level_rises_with_service_and_is_below_summed_quantiles():
    point, q10, q90 = np.full((1, 14), 5.0), np.full((1, 14), 2.0), np.full((1, 14), 9.0)
    low = level_quantile(point, q10, q90, 0.8)[0]
    high = level_quantile(point, q10, q90, 0.95)[0]
    assert low < high < q90.sum()


@pytest.fixture(scope="module")
def client(panel, tmp_path_factory):
    folder = tmp_path_factory.mktemp("bundle")
    X = build_features(panel, np.arange(1700, 1760))
    y = panel.sales[:, 1699:1759].ravel()
    booster = lgb.train({"objective": "regression", "verbose": -1},
                        lgb.Dataset(X, label=y), num_boost_round=3)
    model = folder / "m.txt"
    booster.save_model(str(model))
    fold = {"train_end": 1913}
    write_bundle(panel, fold, folder / "b", {n: model for n in ("point", "q10", "q50", "q90")}, {})
    with TestClient(create_app(folder / "b")) as c:
        yield c


def body(panel, client, **extra):
    s = panel.series.iloc[0]
    return {"item_id": s.item_id, "store_id": s.store_id,
            "as_of_date": client.get("/items").json()["max_as_of_date"], **extra}


def test_health_and_lookup_endpoints(panel, client):
    assert client.get("/health").json()["status"] == "ok"
    s = panel.series.iloc[0]
    assert len(client.get(f"/history/{s.store_id}/{s.item_id}").json()) > 28
    assert client.get("/results").status_code == 200


def test_forecast_returns_28_ordered_quantiles(panel, client):
    r = client.post("/forecast", json=body(panel, client))
    assert r.status_code == 200
    days = r.json()["forecast"]
    assert len(days) == 28
    assert all(d["q10"] <= d["q50"] <= d["q90"] for d in days)


def test_reorder(panel, client):
    r = client.post("/reorder", json=body(panel, client, current_stock=0)).json()
    assert r["order_quantity"] == r["order_up_to_level"]
    assert client.post("/reorder", json=body(panel, client, current_stock=1e6)).json()["order_quantity"] == 0


def test_errors(panel, client):
    assert client.post("/forecast", json=body(panel, client) | {"item_id": "NOPE"}).status_code == 404
    assert client.post("/forecast", json=body(panel, client) | {"as_of_date": "2012-01-01"}).status_code == 422
    assert client.post("/reorder", json=body(panel, client, current_stock=-1)).status_code == 422
