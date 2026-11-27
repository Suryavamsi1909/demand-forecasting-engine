from src.config import load_config


def test_config_loads_with_fixed_seed():
    cfg = load_config()
    assert cfg["seed"] == 42
    assert cfg["forecast"]["horizon"] == 28
    assert len(cfg["forecast"]["folds"]) == 3


def test_lags_respect_horizon():
    cfg = load_config()
    h = cfg["forecast"]["horizon"]
    assert min(cfg["features"]["lags"]) >= h
    assert cfg["features"]["rolling_shift"] >= h
