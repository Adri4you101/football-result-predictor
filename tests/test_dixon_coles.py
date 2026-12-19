from datetime import timedelta

import numpy as np
import pandas as pd
import pytest

from frp.model.dixon_coles import fit, lambdas, matrix

from synthetic import simulate as _simulate


def test_recovers_synthetic_parameters():
    df = _simulate()
    m = fit(df, ref_date=df.date.max() + timedelta(days=1), xi=0.0)
    assert m.attack["Strong"] > m.attack["Weak"]
    assert m.defence["Strong"] < m.defence["Weak"]
    assert 0.1 < m.home_advantage < 0.5


def test_matrix_sums_to_one():
    assert matrix(1.4, 1.1, -0.05).sum() == pytest.approx(1.0)


def test_negative_rho_raises_low_draws():
    a, b = matrix(1.3, 1.0, -0.1), matrix(1.3, 1.0, 0.0)
    assert a[0, 0] > b[0, 0] and a[1, 1] > b[1, 1]


def test_team_without_history_is_finite_and_average():
    df = _simulate()
    m = fit(df, ref_date=df.date.max() + timedelta(days=1), xi=0.0)
    lh, la = lambdas(m, "Promoted", "Other promoted")
    assert np.isfinite(lh) and np.isfinite(la)
    assert lh == pytest.approx(df.home_goals.mean(), rel=0.2)
    assert la == pytest.approx(df.away_goals.mean(), rel=0.2)


def test_ignores_future():
    df = _simulate()
    ref = df.date.max() + timedelta(days=1)
    future = pd.DataFrame([(ref + timedelta(days=5), "Weak", "Strong", 9, 9, np.nan, np.nan, np.nan)],
                          columns=df.columns)
    m1 = fit(df, ref_date=ref)
    m2 = fit(pd.concat([df, future], ignore_index=True), ref_date=ref)
    assert m1.attack == pytest.approx(m2.attack)
    assert m1.rho == pytest.approx(m2.rho)


def _with_competition(df, comp, extra=0.0, seed=7, neutral=False):
    import numpy as np
    rng = np.random.default_rng(seed)
    d = df.copy()
    d["competition"] = comp
    d["neutral"] = neutral
    if extra:
        d["home_goals"] = rng.poisson(d["home_goals"] * np.exp(extra) + 0.3 * extra)
        d["away_goals"] = rng.poisson(d["away_goals"] * np.exp(extra) + 0.3 * extra)
    return d


def test_level_per_competition():
    from synthetic import simulate as sim
    league = _with_competition(sim(seed=1), "LaLiga")
    ucl = _with_competition(sim(seed=2, seasons=3), "Champions", extra=0.3)
    df = pd.concat([league, ucl], ignore_index=True)
    m = fit(df, ref_date=df.date.max() + timedelta(days=1), xi=0.0)
    assert m.level["LaLiga"] == 0.0
    assert 0.15 < m.level["Champions"] < 0.45


def test_neutral_without_advantage():
    df = _simulate()
    m = fit(df, ref_date=df.date.max() + timedelta(days=1), xi=0.0)
    lh_n, la_n = lambdas(m, "B", "C", neutral=True)
    lh, la = lambdas(m, "B", "C")
    assert lh == pytest.approx(lh_n * np.exp(m.home_advantage))
    assert la == pytest.approx(la_n)


def test_unknown_copa_team_is_lower_division():
    df = _simulate()
    m = fit(df, ref_date=df.date.max() + timedelta(days=1), xi=0.0)
    lh_copa, la_copa = lambdas(m, "Third Tier Club", "C", competition="Copa")
    lh_league, la_league = lambdas(m, "Third Tier Club", "C")
    assert lh_copa < lh_league and la_copa > la_league


def test_copa_minnow_stays_below_primera():
    df = _with_competition(_simulate(), "LaLiga")
    day = df.date.max()
    copa = pd.DataFrame([
        (day + timedelta(days=1), "M1", "M2", 3, 0), (day + timedelta(days=2), "M1", "M3", 2, 0),
        (day + timedelta(days=3), "M2", "M3", 1, 1),
    ], columns=["date", "home", "away", "home_goals", "away_goals"]).assign(
        odds_1=np.nan, odds_x=np.nan, odds_2=np.nan, competition="Copa", neutral=False)
    data = pd.concat([df, copa], ignore_index=True)
    m = fit(data, ref_date=day + timedelta(days=4), xi=0.0)
    lh, la = lambdas(m, "M1", "C", competition="Copa")
    assert lh < la  # even at home, the minnow expects fewer goals than an average Primera side


def test_thrashings_between_minnows_do_not_inflate():
    df = _with_competition(_simulate(), "LaLiga")
    day = df.date.max()
    rows = [(day + timedelta(days=k + 1), "M1", f"Weakest{k}", 6, 0) for k in range(8)]
    rows.append((day + timedelta(days=20), "M1", "C", 0, 1))
    copa = pd.DataFrame(rows, columns=["date", "home", "away", "home_goals", "away_goals"]).assign(
        odds_1=np.nan, odds_x=np.nan, odds_2=np.nan, competition="Copa", neutral=False)
    m = fit(pd.concat([df, copa], ignore_index=True), ref_date=day + timedelta(days=30), xi=0.0)
    assert m.attack["M1"] < 0  # eight thrashings of even weaker teams don't make it better than the Primera average


def _fake_minimize(gradient):
    import scipy.optimize as so
    real = so.minimize

    def fake(*a, **k):
        r = real(*a, **k)
        r.success = False
        r.message = "ABNORMAL_TERMINATION_IN_LNSRCH"
        r.jac = np.full_like(r.x, gradient)
        return r
    return fake


def test_accepts_abnormal_stop_with_small_gradient(monkeypatch):
    import frp.model.dixon_coles as dc
    monkeypatch.setattr(dc, "minimize", _fake_minimize(1e-6))
    df = _simulate()
    m = dc.fit(df, ref_date=df.date.max() + timedelta(days=1))
    assert m.attack["Strong"] > m.attack["Weak"]


def test_rejects_abnormal_stop_far_from_optimum(monkeypatch):
    import frp.model.dixon_coles as dc
    monkeypatch.setattr(dc, "minimize", _fake_minimize(5.0))
    df = _simulate()
    with pytest.raises(RuntimeError, match="does not converge"):
        dc.fit(df, ref_date=df.date.max() + timedelta(days=1))


def test_rejects_abnormal_stop_with_nan(monkeypatch):
    import scipy.optimize as so

    import frp.model.dixon_coles as dc
    real = so.minimize

    def fake(*a, **k):
        r = real(*a, **k)
        r.success, r.message = False, "ABNORMAL_TERMINATION_IN_LNSRCH"
        r.x = np.full_like(r.x, np.nan)
        r.jac = np.full_like(r.x, np.nan)
        return r
    monkeypatch.setattr(dc, "minimize", fake)
    df = _simulate()
    with pytest.raises(RuntimeError, match="does not converge"):
        dc.fit(df, ref_date=df.date.max() + timedelta(days=1))


def test_joint_fit_survives_a_huge_trial_step(monkeypatch):
    """Real data where L-BFGS-B tried a step that overflowed exp() and stopped far from the optimum (the joint model
    at 2025-11-03, once finals became neutral): the daily backtest failed from 12 Dec 2026."""
    from datetime import date
    from pathlib import Path

    import frp.cli as cli
    monkeypatch.chdir(Path(__file__).resolve().parents[1])
    m = fit(cli.training(), ref_date=date(2025, 11, 3), xi=0.0019)
    assert all(np.isfinite(v) for v in m.attack.values()) and -0.25 <= m.rho <= 0.25


def test_league_strength_is_learnt_from_matches_between_leagues():
    from datetime import date, timedelta

    import numpy as np
    import pandas as pd

    from frp.model.dixon_coles import fit
    rng = np.random.default_rng(1)
    strong = [f"S{i}" for i in range(6)]
    weak = [f"W{i}" for i in range(6)]
    rows, day = [], date(2025, 8, 1)
    for teams, comp in ((strong, "LaLiga"), (weak, "SC0")):  # each league alone: same goals inside
        for _ in range(2):
            for h in teams:
                for a in teams:
                    if h != a:
                        rows.append((day, h, a, rng.poisson(1.4), rng.poisson(1.1), comp))
                        day += timedelta(days=1)
    for k in range(60):  # between leagues the strong side wins clearly
        s, w = strong[k % 6], weak[(k * 5) % 6]
        h, a, gh, ga = (s, w, rng.poisson(2.2), rng.poisson(0.6)) if k % 2 else (w, s, rng.poisson(0.8), rng.poisson(1.9))
        rows.append((day, h, a, gh, ga, "Champions"))
        day += timedelta(days=1)
    df = pd.DataFrame(rows, columns=["date", "home", "away", "home_goals", "away_goals", "competition"])
    m = fit(df, ref_date=day, league_strength=True)
    assert m.strength["SC0"] < -0.2 and m.strength["LaLiga"] == 0.0
    plain = fit(df, ref_date=day)
    gap = lambda mod: np.mean([mod.attack[t] for t in strong]) - np.mean([mod.attack[t] for t in weak])  # noqa: E731
    assert gap(m) > gap(plain)  # the weak league's teams are no longer pulled up towards the overall average
