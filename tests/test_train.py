import numpy as np

from src.train import sort_quantiles


def test_quantiles_never_cross_or_go_negative():
    q10, q50, q90 = sort_quantiles(np.array([3.0, -1.0]), np.array([1.0, 0.5]), np.array([2.0, 0.2]))
    assert (q10 >= 0).all()
    assert (q10 <= q50).all() and (q50 <= q90).all()
