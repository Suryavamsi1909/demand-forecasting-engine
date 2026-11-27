import numpy as np

from src.baselines import seasonal_naive
from src.metrics import coverage, pinball, revenue_weights, rmsse, rmsse_scale


def test_rmsse_scale_ignores_days_before_first_sale():
    train = np.array([[0, 0, 2, 4, 2]], dtype=float)
    assert rmsse_scale(train)[0] == 4.0


def test_rmsse_perfect_and_undefined():
    actual = np.array([[1.0, 2.0], [1.0, 1.0]])
    scores = rmsse(actual, actual.copy(), np.array([1.0, 0.0]))
    assert scores[0] == 0
    assert np.isnan(scores[1])


def test_pinball_penalises_by_quantile():
    assert np.isclose(pinball(np.array(10.0), np.array(8.0), 0.9), 1.8)
    assert np.isclose(pinball(np.array(8.0), np.array(10.0), 0.9), 0.2)


def test_coverage_and_weights():
    assert coverage(np.array([1, 5]), np.array([0, 0]), np.array([2, 2])) == 0.5
    w = revenue_weights(np.array([[1.0, 1.0], [3.0, 3.0]]), np.ones((2, 2)))
    assert np.allclose(w, [0.25, 0.75])


def test_seasonal_naive_repeats_last_week():
    history = np.arange(21, dtype=float)[None, :]
    preds = seasonal_naive(history, 10)
    assert preds["point"][0].tolist() == [14, 15, 16, 17, 18, 19, 20, 14, 15, 16]
    assert (preds["q10"] <= preds["q50"]).all() and (preds["q50"] <= preds["q90"]).all()
