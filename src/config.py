"""Load config.yaml once; resolve paths relative to the project root."""
from __future__ import annotations

import hashlib
import os
import random
from functools import lru_cache
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = Path(os.environ.get("DFE_CONFIG", ROOT / "config.yaml"))


@lru_cache(maxsize=1)
def load_config() -> dict:
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def config_hash() -> str:
    return hashlib.sha256(CONFIG_PATH.read_bytes()).hexdigest()[:12]


def path(key: str) -> Path:
    p = ROOT / load_config()["paths"][key]
    p.mkdir(parents=True, exist_ok=True)
    return p


def set_seed(seed: int | None = None) -> int:
    seed = load_config()["seed"] if seed is None else seed
    random.seed(seed)
    np.random.seed(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)
    return seed


def mlflow_uri() -> str:
    env = os.environ.get("MLFLOW_TRACKING_URI")
    if env:
        return env
    return "sqlite:///" + (ROOT / load_config()["paths"]["mlflow_db"]).resolve().as_posix()


def setup_mlflow(experiment: str):
    """Point MLflow at the local SQLite store and return the experiment id."""
    import mlflow

    mlflow.set_tracking_uri(mlflow_uri())
    art = (ROOT / load_config()["paths"]["mlflow_artifacts"]).resolve()
    exp = mlflow.get_experiment_by_name(experiment)
    if exp is None:
        exp_id = mlflow.create_experiment(experiment, artifact_location=art.as_uri() + "/" + experiment)
    else:
        exp_id = exp.experiment_id
    mlflow.set_experiment(experiment_id=exp_id)
    return exp_id


def db_url() -> str:
    db = load_config()["database"]
    return "postgresql+psycopg://{u}:{p}@{h}:{port}/{d}".format(
        u=os.environ.get("PGUSER", db["user"]),
        p=os.environ.get("PGPASSWORD", db["password"]),
        h=os.environ.get("PGHOST", db["host"]),
        port=os.environ.get("PGPORT", db["port"]),
        d=os.environ.get("PGDATABASE", db["dbname"]),
    )
