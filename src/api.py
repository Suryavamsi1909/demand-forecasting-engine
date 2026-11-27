"""Stateless FastAPI service that loads a versioned model bundle at startup."""
from __future__ import annotations

import datetime as dt
import json
import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.config import ROOT, load_config
from src.features import build_features
from src.inventory import level_quantile
from src.panel import Panel
from src.train import sort_quantiles

log = logging.getLogger("dfe.api")
logging.basicConfig(level=logging.INFO, format="%(message)s")


class Bundle:
    def __init__(self, folder: Path):
        self.manifest = json.loads((folder / "manifest.json").read_text())
        self.series = pd.read_csv(folder / "series.csv")
        self.calendar = pd.read_parquet(folder / "calendar.parquet")
        with np.load(folder / "snapshot.npz") as snap:
            tail, self.price = snap["sales"], snap["price"]
        first = self.manifest["first_snapshot_day"]
        self.sales = np.full((len(self.series), self.manifest["last_day"]), np.nan, dtype=np.float32)
        self.sales[:, first - 1 :] = tail
        self.models = {n: lgb.Booster(model_file=str(folder / f"{n}.txt"))
                       for n in ("point", "q10", "q50", "q90")}
        results = folder / "results.json"
        self.results = json.loads(results.read_text(encoding="utf-8")) if results.exists() else {}
        self.index = {(r.item_id, r.store_id): i for i, r in enumerate(self.series.itertuples())}
        self.day_of = {d.date(): n for d, n in zip(self.calendar.date, self.calendar.d_num)}

    def date_of(self, day: int) -> dt.date:
        return self.calendar.date.iloc[day - 1].date()

    def row(self, item_id: str, store_id: str) -> int:
        if (item_id, store_id) not in self.index:
            raise HTTPException(404, f"Unknown item/store: {item_id} at {store_id}")
        return self.index[(item_id, store_id)]

    def forecast(self, item_id: str, store_id: str, as_of: dt.date) -> pd.DataFrame:
        i = self.row(item_id, store_id)
        low, high = self.manifest["train_end_day"], self.manifest["last_day"]
        day = self.day_of.get(as_of)
        if day is None or not low <= day <= high:
            raise HTTPException(422, f"as_of_date must be between {self.date_of(low)} and "
                                     f"{self.date_of(high)}")
        # Only sales up to the as-of day are visible to the features.
        panel = Panel(self.series.iloc[[i]], self.sales[[i], :day], self.price[[i]], self.calendar)
        days = np.arange(day + 1, day + load_config()["forecast"]["horizon"] + 1)
        X = build_features(panel, days, self.manifest["levels"])
        raw = {n: m.predict(X) for n, m in self.models.items()}
        q10, q50, q90 = sort_quantiles(raw["q10"], raw["q50"], raw["q90"])
        return pd.DataFrame({"date": [self.date_of(d) for d in days], "q10": q10, "q50": q50, "q90": q90,
                             "mean": np.clip(raw["point"], 0, None)})


class ForecastRequest(BaseModel):
    item_id: str = Field(examples=["FOODS_3_090"])
    store_id: str = Field(examples=["CA_1"])
    as_of_date: dt.date


class ForecastDay(BaseModel):
    date: dt.date
    q10: float
    q50: float
    q90: float
    mean: float


class ForecastResponse(BaseModel):
    item_id: str
    store_id: str
    as_of_date: dt.date
    model_version: str
    forecast: list[ForecastDay]


class ReorderRequest(ForecastRequest):
    current_stock: float = Field(ge=0, le=1_000_000)
    on_order: float = Field(default=0, ge=0, le=1_000_000)


class ReorderResponse(BaseModel):
    item_id: str
    store_id: str
    as_of_date: dt.date
    model_version: str
    order_quantity: int
    order_up_to_level: int
    protection_days: int
    expected_demand: float
    service_level: float
    note: str


def create_app(artifact_dir: str | Path | None = None) -> FastAPI:
    version = load_config()["api"]["model_version"]
    folder = Path(artifact_dir or os.environ.get("DFE_ARTIFACT_DIR", ROOT / "artifacts" / f"model-{version}"))

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.bundle = Bundle(folder)
        if (folder / "figures").is_dir():
            app.mount("/figures", StaticFiles(directory=folder / "figures"), name="figures")
        yield

    app = FastAPI(title="Demand Forecasting and Inventory Decision Engine", version=version, lifespan=lifespan)
    origins = os.environ.get("DFE_CORS_ORIGINS", "http://localhost:5173,http://localhost:8080")
    app.add_middleware(CORSMiddleware, allow_origins=origins.split(","), allow_methods=["GET", "POST"],
                       allow_headers=["*"])

    @app.middleware("http")
    async def access_log(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        log.info(json.dumps({"method": request.method, "path": request.url.path,
                             "status": response.status_code,
                             "ms": round((time.perf_counter() - start) * 1000, 1)}))
        return response

    def bundle() -> Bundle:
        return app.state.bundle

    @app.get("/health")
    def health():
        m = bundle().manifest
        return {"status": "ok", "model_version": m["model_version"], "git_sha": m.get("git_sha"),
                "mlflow_run_id": m.get("mlflow_run_id")}

    @app.get("/items")
    def items():
        b = bundle()
        low, high = b.manifest["train_end_day"], b.manifest["last_day"]
        return {"stores": sorted(b.series.store_id.unique()), "items": sorted(b.series.item_id.unique()),
                "min_as_of_date": b.date_of(low), "max_as_of_date": b.date_of(high)}

    @app.get("/history/{store_id}/{item_id}")
    def history(store_id: str, item_id: str):
        b = bundle()
        i = b.row(item_id, store_id)
        days = range(b.manifest["first_snapshot_day"], b.manifest["last_day"] + 1)
        return [{"date": b.date_of(d), "sales": float(b.sales[i, d - 1])} for d in days]

    @app.get("/results")
    def results():
        return bundle().results

    @app.post("/forecast", response_model=ForecastResponse)
    def forecast(req: ForecastRequest):
        table = bundle().forecast(req.item_id, req.store_id, req.as_of_date)
        return {**req.model_dump(), "model_version": bundle().manifest["model_version"],
                "forecast": table.to_dict("records")}

    @app.post("/reorder", response_model=ReorderResponse)
    def reorder(req: ReorderRequest):
        inv = load_config()["inventory"]
        cover = inv["lead_time_days"] + inv["review_period_days"]
        f = bundle().forecast(req.item_id, req.store_id, req.as_of_date).head(cover)
        service = inv["policy_b_headline"]
        level = int(level_quantile(*(f[c].to_numpy()[None, :] for c in ("mean", "q10", "q90")), service)[0])
        quantity = int(np.ceil(max(0.0, level - req.current_stock - req.on_order)))
        return {**req.model_dump(), "model_version": bundle().manifest["model_version"],
                "order_quantity": quantity, "order_up_to_level": level, "protection_days": cover,
                "expected_demand": round(float(f["mean"].sum()), 2), "service_level": service,
                "note": "Based on assumed lead time and review period, not real replenishment data."}

    return app


app = create_app()
