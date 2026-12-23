"""Everything at once (Adrián, 2026-12-23): odds + Dixon-Coles + recent form + xG + Elo in one weighted mix.

Each source gives a full score matrix per match, built only with earlier matches (weekly walk-forward):
  odds     production: Dixon-Coles fitted to the match's 1X2 + over/under 2.5 odds
  dc       Dixon-Coles on goals, time decay ξ = 0.0019/day (the current team model)
  recent   Dixon-Coles on goals with heavy decay ξ = 0.015/day (≈ ×0.9 per week: "current form")
  xg       Dixon-Coles trained on BSD's xG instead of goals (LaLiga only)
  elo      own Elo's 1X2 (K = 10, goal-difference multiplier, experiments/elo) in the Dixon-Coles score shape
The mix is a weighted average of the matrices (linear pool); weights are chosen on 2025/26 by exact-score
likelihood (the score itself, not just the 1X2) and measured once on 2026/27 against production.

Usage: .venv/bin/python -m experiments.ensemble.compare   (needs data/raw/bsd/xg/LaLiga.csv; writes docs/research/ENSEMBLE.md)
"""
from collections import Counter
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from experiments.elo.core import elo_probs, fit_logit, outcome_of, run_elo
from experiments.xg.compare import training as xg_training
from experiments.xg.compare import with_xg
from frp.cli import RAW, training
from frp.evaluation import _monday
from frp.kicktipp import best_prediction, points
from frp.model.dixon_coles import fit, lambdas, matrix
from frp.model.market import blend, implied_probs, market_goals_matrix, prob_1x2
from frp.sources.couk import load_matches
from frp.teams_europe import european_name  # same names as the Elo's history ("Manchester City")

SEL = (date(2025, 7, 1), date(2026, 7, 1))
TEST = (date(2026, 7, 1), date(2027, 7, 1))
OUT = Path("docs/research/ENSEMBLE.md")
rng = np.random.default_rng(5)
CAP = 10


def walk(train: pd.DataFrame, rows: pd.DataFrame, xi: float) -> list[np.ndarray]:
    fits, out = {}, []
    for f in rows.itertuples():
        mon = _monday(f.date)
        if mon not in fits:
            fits[mon] = fit(train, ref_date=mon, xi=xi)
        lh, la = lambdas(fits[mon], f.home, f.away)
        out.append(matrix(lh, la, fits[mon].rho))
    return out


def at(m, a):
    return m[min(a[0], CAP), min(a[1], CAP)]


def fit_weights(comps: dict, actual) -> dict:
    names = list(comps)
    lik = np.array([[at(m, a) for m, a in zip(comps[k], actual)] for k in names])  # (k, n)

    def nll(z):
        w = np.exp(z - z.max())
        w /= w.sum()
        return -np.mean(np.log(np.clip(w @ lik, 1e-12, None)))
    best = min((minimize(nll, z0, method="Nelder-Mead", options={"maxiter": 4000, "xatol": 1e-6, "fatol": 1e-9})
                for z0 in [np.zeros(len(names))] + [np.eye(len(names))[i] * 3 for i in range(len(names))]),
               key=lambda r: r.fun)
    w = np.exp(best.x - best.x.max())
    return dict(zip(names, w / w.sum()))


def pool(comps, w):
    n = len(next(iter(comps.values())))
    return [sum(w[k] * comps[k][i] for k in w) for i in range(n)]


def scores(mats, actual):
    o = [0 if a > b else 1 if a == b else 2 for a, b in actual]
    p = np.array([prob_1x2(m) for m in mats])
    ll1x2 = -np.log(np.clip(p[np.arange(len(o)), o], 1e-12, None))
    llex = np.log(np.clip([at(m, a) for m, a in zip(mats, actual)], 1e-12, None))
    picks = [best_prediction(m)[0] for m in mats]
    pts = np.array([points(s, a) for s, a in zip(picks, actual)], float)
    return pts, llex, ll1x2, picks


def ci(d, digits=3):
    n = len(d)
    b = [d[rng.integers(0, n, n)].mean() for _ in range(3000)]
    lo, hi = np.percentile(b, [2.5, 97.5])
    return f"{d.mean():+.{digits}f} [{lo:+.{digits}f}; {hi:+.{digits}f}]"


full = training(segunda=True).copy()
full["date"] = pd.to_datetime(full["date"]).dt.date
full["neutral"] = full["neutral"].fillna(False).astype(bool)
full = full.sort_values("date", kind="stable").reset_index(drop=True)
d_elo = run_elo(full, 10, True)
ELO = {(r.date, r.home, r.away): d for r, d in zip(full.itertuples(), d_elo)}
OUTC = outcome_of(full["home_goals"].to_numpy(), full["away_goals"].to_numpy())

lines = ["# Everything at once: odds + Dixon-Coles + recent form + xG + Elo", "",
         "Generated with `experiments/ensemble/compare.py`. Each source gives a score matrix per match from earlier "
         "matches only; the mix is a weighted average whose weights are chosen on **2025/26** by exact-score "
         "likelihood and measured once on **2026/27** against production (paired 95% bootstrap CI).", "",
         "Sources: **odds** (production: 1X2 + over/under 2.5), **dc** (Dixon-Coles on goals, ξ 0.0019/day), "
         "**recent** (Dixon-Coles with ×0.9 per week decay: current form), **xg** (Dixon-Coles on BSD's xG, LaLiga "
         "only), **elo** (own Elo, `ELO.md`).", ""]

for league, paths, norm, code in (("LaLiga", sorted(RAW.glob("SP1_*.csv")), None, "LaLiga"),
                                  ("Premier", sorted((RAW / "europe").glob("E0_*.csv")), european_name, "E0")):
    hist = load_matches(paths) if norm is None else load_matches(paths, normalizer=norm)
    hist["date"] = pd.to_datetime(hist["date"]).dt.date
    rows = hist[(hist["date"] >= SEL[0])].copy()
    ok = [implied_probs(f.odds_1, f.odds_x, f.odds_2) is not None and f.odds_over25 > 1 and f.odds_under25 > 1
          and (f.date, f.home, f.away) in ELO for f in rows.itertuples()]
    rows = rows[ok].reset_index(drop=True)
    actual = list(zip(rows["home_goals"].astype(int), rows["away_goals"].astype(int)))
    comps = {}
    comps["odds"] = []
    for f in rows.itertuples():
        p = implied_probs(f.odds_1, f.odds_x, f.odds_2)
        po = (1 / f.odds_over25) / (1 / f.odds_over25 + 1 / f.odds_under25)
        comps["odds"].append(market_goals_matrix(p, po))
    comps["dc"] = walk(hist, rows, 0.0019)
    comps["recent"] = walk(hist, rows, 0.015)
    if league == "LaLiga":
        xg = with_xg(hist)
        comps["xg"] = walk(xg_training(xg, 0.0), rows, 0.0019)
    # Elo: logit for this league chosen on 2025/26
    lg = (full["competition"] == code).to_numpy()
    sel_rows = lg & full["date"].between(*SEL, inclusive="left").to_numpy()
    theta = fit_logit(d_elo[sel_rows], np.zeros(sel_rows.sum(), bool), OUTC[sel_rows])
    p_elo = elo_probs(np.array([ELO[(f.date, f.home, f.away)] for f in rows.itertuples()]), np.zeros(len(rows), bool), theta)
    comps["elo"] = [blend(m, tuple(p), 0.0) for m, p in zip(comps["dc"], p_elo)]

    in_sel = (rows["date"] < SEL[1]).to_numpy()
    sel = {k: [m for m, s in zip(v, in_sel) if s] for k, v in comps.items()}
    test = {k: [m for m, s in zip(v, in_sel) if not s] for k, v in comps.items()}
    a_sel = [a for a, s in zip(actual, in_sel) if s]
    a_test = [a for a, s in zip(actual, in_sel) if not s]
    w_all = fit_weights(sel, a_sel)
    w_team = fit_weights({k: v for k, v in sel.items() if k != "odds"}, a_sel)

    prod = scores(test["odds"], a_test)
    lines += [f"## {league}: 2026/27, {len(a_test)} matches (weights chosen on {len(a_sel)} matches of 2025/26)", "",
              "Weights chosen, everything: " + ", ".join(f"**{k}** {v:.0%}" for k, v in w_all.items()), "",
              "Weights chosen, without the odds: " + ", ".join(f"{k} {v:.0%}" for k, v in w_team.items()), "",
              "| Strategy | Pts/match | Δ pts vs production | Exact-score log-lik | Δ log-lik | 1X2 log-loss | Exact hits | Most common picks |",
              "|---|---|---|---|---|---|---|---|"]
    cands = [("**Production (odds)**", test["odds"])] + [(f"{k} alone", test[k]) for k in test if k != "odds"] + [
        ("Mix without the odds", pool(test, w_team)), ("**Mix of everything**", pool(test, w_all))]
    for name, mats in cands:
        pts, llex, ll1, picks = scores(mats, a_test)
        exact = np.mean([p == a for p, a in zip(picks, a_test)])
        top = ", ".join(f"{a}-{b} {c / len(picks):.0%}" for (a, b), c in Counter(picks).most_common(4))
        ref = name.startswith("**Production")
        lines.append(f"| {name} | {pts.mean():.3f} | {'–' if ref else ci(pts - prod[0])} | {llex.mean():.4f} | "
                     f"{'–' if ref else ci(llex - prod[1], 4)} | {ll1.mean():.4f} | {exact:.1%} | {top} |")
    sp = {k: scores(v, a_sel)[0].mean() for k, v in sel.items()}
    lines += ["", "Same sources on 2025/26 (where the weights were chosen), pts/match: "
              + ", ".join(f"{k} {v:.3f}" for k, v in sp.items()), ""]
    print(league, "done", flush=True)

OUT.write_text("\n".join(lines) + "\n")
print("\n".join(lines))
