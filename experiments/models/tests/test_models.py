"""Quick checks of the comparison's models (analytical gradients and matrices).

Run from the root: PYTHONPATH=. .venv/bin/python -m pytest experiments/models/tests
"""
from datetime import date

import numpy as np
import pytest
from scipy.optimize import approx_fprime

from experiments.models import bivariate, common, market, negative_binomial, sarimax
from frp.model.market import prob_1x2


@pytest.fixture(scope="module")
def matches():
    return common.load()


@pytest.mark.parametrize("module", [bivariate, negative_binomial])
def test_analytical_gradient(module, matches):
    module.fit(matches, date(2024, 1, 8))
    f, size = module.fit.last_objective
    rng = np.random.default_rng(1)
    for _ in range(3):
        p = rng.normal(0, 0.2, size=size)
        p[-1] = np.log(0.1)
        num = approx_fprime(p, lambda q: f(q)[0], 1e-6)
        assert np.allclose(f(p)[1], num, rtol=1e-3, atol=1e-2)


@pytest.mark.parametrize("module", [bivariate, negative_binomial, sarimax])
def test_matrix_sums_to_one_and_no_leakage(module, matches):
    cutoff = date(2025, 1, 6)
    m = module.fit(matches, cutoff)
    future = matches[matches["date"] >= cutoff].copy()
    future["home_goals"] = 9  # absurd results after the cutoff: they can't change anything
    import pandas as pd
    m2 = module.fit(pd.concat([matches[matches["date"] < cutoff], future]), cutoff)
    row = matches[matches["date"] >= cutoff].iloc[0]
    assert m.matrix(row).sum() == pytest.approx(1.0)
    assert np.allclose(m.matrix(row), m2.matrix(row))


def test_market_goals_reproduces_odds(matches):
    row = matches.iloc[100]
    m = market.goals_matrix(row)
    p = market.p1x2(row)
    assert prob_1x2(m)[0] == pytest.approx(p[0], abs=1e-6)
    assert prob_1x2(m)[2] == pytest.approx(p[2], abs=1e-6)
    i, j = np.indices(m.shape)
    assert m[(i + j) > 2].sum() == pytest.approx(market.prob_over25(row.odds_over25, row.odds_under25), abs=1e-6)


def test_vectorised_prediction_same_as_frp():
    from experiments.models.compare import predictions
    from frp.kicktipp import best_prediction
    rng = np.random.default_rng(0)
    ms = np.array([common.poisson_matrix(*rng.uniform(0.3, 3, 2), rng.uniform(-0.2, 0.2)) for _ in range(200)]
                  + [common.poisson_matrix(1.2, 1.2)])
    picks = predictions(ms)
    assert all(tuple(int(v) for v in picks[k]) == best_prediction(ms[k])[0] for k in range(len(ms)))


def test_rps():
    assert common.rps((1, 0, 0), (2, 0)) == 0
    assert common.rps((0, 0, 1), (2, 0)) == pytest.approx(1.0)
