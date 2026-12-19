"""Dixon-Coles (1997) model with time weighting and L2 penalty.

λ_home = exp(mean + level[comp] + home_advantage·(not neutral) + attack[home] + defence[away])
λ_away = exp(mean + level[comp] + attack[away] + defence[home])
(positive defence = concedes more; level[LaLiga] = 0). τ correction for 0-0, 1-0, 0-1 and 1-1.
"""
from dataclasses import dataclass, field
from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import poisson

RHO_LIMIT = 0.25
GRADIENT_TOLERANCE = 1e-2
ETA_LIMIT = 15.0  # cap on log λ inside the objective (see `fit`)
BASE_COMPETITION = "LaLiga"
# Copa team without history = lower division: (attack, defence) below the Primera average.
LOWER_DIVISION_PRIOR = (-0.4, 0.4)


@dataclass
class DCModel:
    attack: dict[str, float]
    defence: dict[str, float]
    home_advantage: float
    rho: float
    mean: float
    level: dict[str, float] = field(default_factory=lambda: {BASE_COMPETITION: 0.0})
    strength: dict[str, float] = field(default_factory=dict)  # per league (only with league_strength)


def _tau_and_derivatives(x, y, lh, la, rho):
    tau = np.ones_like(lh)
    d_lh = np.zeros_like(lh)  # d log τ / d log λh
    d_la = np.zeros_like(lh)
    d_rho = np.zeros_like(lh)
    m = (x == 0) & (y == 0)
    tau[m] = 1 - lh[m] * la[m] * rho
    d_lh[m] = d_la[m] = -lh[m] * la[m] * rho / tau[m]
    d_rho[m] = -lh[m] * la[m] / tau[m]
    m = (x == 0) & (y == 1)
    tau[m] = 1 + lh[m] * rho
    d_lh[m] = lh[m] * rho / tau[m]
    d_rho[m] = lh[m] / tau[m]
    m = (x == 1) & (y == 0)
    tau[m] = 1 + la[m] * rho
    d_la[m] = la[m] * rho / tau[m]
    d_rho[m] = la[m] / tau[m]
    m = (x == 1) & (y == 1)
    tau[m] = 1 - rho
    d_rho[m] = -1 / tau[m]
    return tau, d_lh, d_la, d_rho


CUPS = {"Champions", "Copa"}


def _home_leagues(df: pd.DataFrame, comp_col: pd.Series, teams: list[str]) -> list[str | None]:
    """Each team's league: that of its most recent league match (None if it only plays cups)."""
    league = df[~comp_col.isin(CUPS)].assign(c=comp_col).sort_values("date", kind="stable")
    last = {}
    for r in league.itertuples():
        last[r.home] = last[r.away] = r.c
    return [last.get(e) for e in teams]


def fit(matches: pd.DataFrame, ref_date: date, xi: float = 0.0019, ridge: float = 2.0,
        league_strength: bool = False) -> DCModel:
    """With `league_strength`, the L2 penalty pulls each team towards its league's strength s[league] (attack +s,
    defence −s) instead of towards 0; s[LaLiga] = 0 and the other leagues' s are learnt from the matches between
    leagues (Champions League, Copa). Without it, every team is pulled towards the same average."""
    df = matches[pd.to_datetime(matches["date"]) < pd.Timestamp(ref_date)]
    if "competition" in df:
        # Copa matches between two teams that play no league we load (minnows): they say nothing about how
        # they'll do against a rated side and, with thrashings in early rounds, they inflate the minnows.
        # Against a Primera, Segunda or Champions League side they are kept.
        comp = df["competition"].fillna(BASE_COMPETITION)
        rated = comp != "Copa"
        known = set(df.loc[rated, "home"]) | set(df.loc[rated, "away"])
        # the filter is only for the Copa: foreign leagues stay whole
        df = df[(comp != "Copa") | df["home"].isin(known) | df["away"].isin(known)]
    if df.empty:
        raise ValueError("No matches before ref_date to fit the model")
    teams = sorted(set(df["home"]) | set(df["away"]))
    idx = {e: i for i, e in enumerate(teams)}
    n = len(teams)
    h = df["home"].map(idx).to_numpy()
    a = df["away"].map(idx).to_numpy()
    x = df["home_goals"].to_numpy(dtype=float)
    y = df["away_goals"].to_numpy(dtype=float)
    days = (pd.Timestamp(ref_date) - pd.to_datetime(df["date"])).dt.days.to_numpy(dtype=float)
    w = np.exp(-xi * days)
    comp_col = df["competition"].fillna(BASE_COMPETITION) if "competition" in df else pd.Series(BASE_COMPETITION, index=df.index)
    others = sorted(set(comp_col) - {BASE_COMPETITION})
    cidx = comp_col.map({c: i for i, c in enumerate(others)}).fillna(-1).astype(int).to_numpy()
    nc = len(others)
    at_home = (1.0 - df["neutral"].fillna(False).astype(float).to_numpy()) if "neutral" in df else np.ones(len(df))
    with_level = cidx >= 0
    # Teams that only appear in the Copa (lower divisions): the L2 penalty pulls them towards
    # LOWER_DIVISION_PRIOR instead of towards the mean, so that two wins against other minnows don't
    # put them above a Primera side.
    # (teams that only appear in the Copa; those from foreign leagues are not "lower")
    top_level = set(df.loc[comp_col != "Copa", "home"]) | set(df.loc[comp_col != "Copa", "away"])
    target_at = np.array([0.0 if e in top_level else LOWER_DIVISION_PRIOR[0] for e in teams])
    target_de = np.array([0.0 if e in top_level else LOWER_DIVISION_PRIOR[1] for e in teams])
    # league strength: team i is pulled towards (s[g], −s[g]) + its base target; g = its league group
    leagues = _home_leagues(df, comp_col, teams) if league_strength else [None] * n
    groups = sorted({g for g in leagues if g and g != BASE_COMPETITION})
    gidx = np.array([groups.index(g) if g in groups else -1 for g in leagues], dtype=int)
    ng = len(groups)
    in_group = gidx >= 0
    off = 2 * n + 3 + nc  # where the strengths start in p

    def objective(p):
        at, de, mu, home, rho = p[:n], p[n:2 * n], p[2 * n], p[2 * n + 1], p[2 * n + 2]
        lvl = np.where(with_level, p[2 * n + 3:][np.maximum(cidx, 0)] if nc else 0.0, 0.0)
        eta_h = mu + lvl + home * at_home + at[h] + de[a]
        eta_a = mu + lvl + at[a] + de[h]
        # A trial step of the line search can be huge: without a cap exp() overflows, everything turns NaN and
        # L-BFGS-B stops far from the optimum. Capped, the objective stays finite and the line search backs off.
        # The cap (λ ≤ e^15) is never active near the optimum (λ ≈ 0.2–4 goals).
        eta_h, eta_a = np.clip(eta_h, -ETA_LIMIT, ETA_LIMIT), np.clip(eta_a, -ETA_LIMIT, ETA_LIMIT)
        lh, la = np.exp(eta_h), np.exp(eta_a)
        tau, t_lh, t_la, t_rho = _tau_and_derivatives(x, y, lh, la, rho)
        ll = w * (x * eta_h - lh + y * eta_a - la + np.log(np.maximum(tau, 1e-10)))  # log λ = η: no log(0)
        g_lh = w * (x - lh + t_lh)
        g_la = w * (y - la + t_la)
        grad = np.zeros_like(p)
        grad[:n] = np.bincount(h, g_lh, n) + np.bincount(a, g_la, n)
        grad[n:2 * n] = np.bincount(a, g_lh, n) + np.bincount(h, g_la, n)
        grad[2 * n] = g_lh.sum() + g_la.sum()
        grad[2 * n + 1] = (g_lh * at_home).sum()
        grad[2 * n + 2] = (w * t_rho).sum()
        if nc:
            grad[2 * n + 3:off] = np.bincount(cidx[with_level], (g_lh + g_la)[with_level], nc)
        sg = np.where(in_group, p[off:][np.maximum(gidx, 0)] if ng else 0.0, 0.0)
        da, dd = at - target_at - sg, de - target_de + sg
        f = -ll.sum() + ridge * (da @ da + dd @ dd)
        grad = -grad
        grad[:n] += 2 * ridge * da
        grad[n:2 * n] += 2 * ridge * dd
        if ng:
            grad[off:] = np.bincount(gidx[in_group], (-2 * ridge * da + 2 * ridge * dd)[in_group], ng)
        return f, grad

    p0 = np.zeros(2 * n + 3 + nc + ng)
    p0[:n], p0[n:2 * n] = target_at, target_de
    p0[2 * n] = np.log(max((x.mean() + y.mean()) / 2, 0.1))
    p0[2 * n + 1] = 0.25
    bounds = [(None, None)] * (2 * n + 2) + [(-RHO_LIMIT, RHO_LIMIT)] + [(None, None)] * (nc + ng)
    res = minimize(objective, p0, jac=True, method="L-BFGS-B", bounds=bounds)
    # L-BFGS-B sometimes stops with ABNORMAL_TERMINATION_IN_LNSRCH already at the optimum: accepted if the gradient is small
    # (projected gradient: if rho sits on its bound, the push beyond it doesn't count)
    jac = np.array(res.jac, dtype=float)
    r = 2 * n + 2
    if (res.x[r] >= RHO_LIMIT and jac[r] < 0) or (res.x[r] <= -RHO_LIMIT and jac[r] > 0):
        jac[r] = 0.0
    near_optimum = np.all(np.isfinite(res.x)) and np.max(np.abs(jac)) <= GRADIENT_TOLERANCE
    if not np.all(np.isfinite(res.x)) or (not res.success and not near_optimum):
        raise RuntimeError(f"Dixon-Coles does not converge: {res.message}")
    p = res.x
    at, de = p[:n] - p[:n].mean(), p[n:2 * n] - p[n:2 * n].mean()
    mu = p[2 * n] + p[:n].mean() + p[n:2 * n].mean()
    return DCModel(
        attack={e: float(at[i]) for e, i in idx.items()},
        defence={e: float(de[i]) for e, i in idx.items()},
        home_advantage=float(p[2 * n + 1]),
        rho=float(p[2 * n + 2]),
        mean=float(mu),
        level={BASE_COMPETITION: 0.0, **{c: float(p[2 * n + 3 + i]) for i, c in enumerate(others)}},
        strength={BASE_COMPETITION: 0.0, **{g: float(p[off + i]) for i, g in enumerate(groups)}},
    )


def _strength(model: DCModel, team: str, competition: str) -> tuple[float, float]:
    if team in model.attack:
        return model.attack[team], model.defence[team]
    return LOWER_DIVISION_PRIOR if competition == "Copa" else (0.0, 0.0)


def lambdas(model: DCModel, home: str, away: str, competition: str = BASE_COMPETITION,
            neutral: bool = False) -> tuple[float, float]:
    at_h, de_h = _strength(model, home, competition)
    at_a, de_a = _strength(model, away, competition)
    base = model.mean + model.level.get(competition, 0.0)
    lh = np.exp(base + (0.0 if neutral else model.home_advantage) + at_h + de_a)
    la = np.exp(base + at_a + de_h)
    return float(lh), float(la)


def matrix(lambda_home: float, lambda_away: float, rho: float, max_goals: int = 10) -> np.ndarray:
    g = np.arange(max_goals + 1)
    m = np.outer(poisson.pmf(g, lambda_home), poisson.pmf(g, lambda_away))
    m[0, 0] *= 1 - lambda_home * lambda_away * rho
    m[0, 1] *= 1 + lambda_home * rho
    m[1, 0] *= 1 + lambda_away * rho
    m[1, 1] *= 1 - rho
    m = np.clip(m, 0, None)
    return m / m.sum()
