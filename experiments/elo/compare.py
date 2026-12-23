"""Elo against and inside the current model (idea from Adrián, 2026-12-23).

An own Elo (World Football Elo style, optional goal-difference multiplier) runs once over every match in date order
(LaLiga, Segunda, 10 foreign leagues, Champions League and Copa at 90'), so each match only sees earlier results.
Its rating gap becomes a 1X2 through an ordered logit (home advantage, draw width and scale per competition).
Primera RFEF group 1 (Cacereño) has its own Elo. Everything is chosen on 2025/26 (K, multiplier, logit, weights) and
measured once on 2026/27, with a paired bootstrap against the reference.

Strategies: the Dixon-Coles model alone (production without odds), Elo alone (its 1X2 in the Dixon-Coles score
shape), Dixon-Coles + Elo, production with odds, production + Elo.

Usage: .venv/bin/python -m experiments.elo.compare   (writes docs/research/ELO.md)
"""
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from frp.cli import history, rfef_data, training
from frp.evaluation import _monday, predictions
from frp.kicktipp import best_prediction, points
from frp.model.dixon_coles import fit, lambdas, matrix
from frp.model.knockout import CHAMPIONS_LEAGUE_PHASE_DRAW_FACTOR, adjust_draws
from frp.model.market import blend, implied_probs, market_goals_matrix, prob_1x2

SEL = (date(2025, 7, 1), date(2026, 7, 1))
TEST = (date(2026, 7, 1), date(2027, 7, 1))
KS = (10, 15, 20, 30, 45)
WEIGHTS = (0.0, 0.1, 0.2, 0.3, 0.5, 0.7, 1.0)  # weight of Elo's 1X2
OUT = Path("docs/research/ELO.md")
rng = np.random.default_rng(11)


# ---------- Elo ----------
def run_elo(df: pd.DataFrame, k: float, gd: bool, home_pts: float = 60.0) -> np.ndarray:
    """Pre-match rating gap (home − away, no home advantage) of every row, in df's order (sorted by date)."""
    r: dict[str, float] = {}
    out = np.empty(len(df))
    neutral = df["neutral"].fillna(False).to_numpy() if "neutral" in df else np.zeros(len(df), bool)
    for i, (h, a, hg, ag) in enumerate(zip(df["home"], df["away"], df["home_goals"], df["away_goals"])):
        rh, ra = r.get(h, 1500.0), r.get(a, 1500.0)
        out[i] = rh - ra
        e = 1 / (1 + 10 ** (-(rh - ra + (0 if neutral[i] else home_pts)) / 400))
        s = 1.0 if hg > ag else 0.5 if hg == ag else 0.0
        g = abs(hg - ag)
        mult = (1 if g <= 1 else 1.5 if g == 2 else (11 + g) / 8) if gd else 1
        r[h], r[a] = rh + k * mult * (s - e), ra - k * mult * (s - e)
    return out


def elo_probs(d: np.ndarray, neutral: np.ndarray, theta) -> np.ndarray:
    h, delta, c = theta
    z = c * (d + np.where(neutral, 0, h)) * np.log(10) / 400
    p1 = 1 / (1 + np.exp(-(z - delta)))
    p2 = 1 / (1 + np.exp(-(-z - delta)))
    px = np.clip(1 - p1 - p2, 1e-4, 1)
    p = np.stack([p1, px, p2], 1)
    return p / p.sum(1, keepdims=True)


def fit_logit(d, neutral, outcome) -> tuple:
    def nll(t):
        p = elo_probs(d, neutral, (t[0], abs(t[1]), abs(t[2])))
        return -np.mean(np.log(p[np.arange(len(d)), outcome]))
    t = minimize(nll, [60, 0.6, 1.0], method="Nelder-Mead", options={"maxiter": 2000}).x
    return (t[0], abs(t[1]), abs(t[2]))


def outcome_of(hg, ag):
    return np.where(hg > ag, 0, np.where(hg == ag, 1, 2))


# ---------- Dixon-Coles walk-forward ----------
def dc_rows(train: pd.DataFrame, comp: str, rows: pd.DataFrame) -> list[np.ndarray]:
    """Weekly fit with earlier matches only; matrix at 90' (league-phase draws ×0.6 as in production)."""
    out, fits = [], {}
    for f in rows.itertuples():
        monday = _monday(f.date)
        if monday not in fits:
            fits[monday] = fit(train, ref_date=monday, xi=0.0019)
        model = fits[monday]
        lh, la = lambdas(model, f.home, f.away, competition=comp, neutral=bool(f.neutral))
        m = matrix(lh, la, model.rho)
        if comp == "Champions" and f.round == "league-phase":
            m = adjust_draws(m, CHAMPIONS_LEAGUE_PHASE_DRAW_FACTOR)
        out.append(m)
    return out


# ---------- metrics ----------
def metrics(mats, actual):
    o = np.array([0 if a > b else 1 if a == b else 2 for a, b in actual])
    p = np.array([prob_1x2(m) for m in mats])
    ll = -np.log(np.clip(p[np.arange(len(o)), o], 1e-9, 1))
    pts = np.array([points(best_prediction(m)[0], a) for m, a in zip(mats, actual)], float)
    return ll, pts


def ci(diff):
    n = len(diff)
    b = [diff[rng.integers(0, n, n)].mean() for _ in range(3000)]
    lo, hi = np.percentile(b, [2.5, 97.5])
    return f"{diff.mean():+.3f} [{lo:+.3f}; {hi:+.3f}]"


def ci4(diff):
    n = len(diff)
    b = [diff[rng.integers(0, n, n)].mean() for _ in range(3000)]
    lo, hi = np.percentile(b, [2.5, 97.5])
    return f"{diff.mean():+.4f} [{lo:+.4f}; {hi:+.4f}]"


def with_elo(mats, p_elo, w):
    return [blend(m, tuple(pe), 1 - w) if w > 0 else m for m, pe in zip(mats, p_elo)]


lines = ["# Elo against and inside the current model", "",
         "Generated with `experiments/elo/compare.py`. Own Elo over every match since July 2023 in date order "
         "(each match only sees earlier results); ClubElo's API did not answer (timeout), so it isn't used. "
         "K, goal-difference multiplier, the 1X2 logit and the blend weights are chosen on **2025/26** and measured "
         "once on **2026/27**. Log-loss = 1X2 (lower is better); points = Kicktipp at 90' (win 2/3/6, draw 3/6). "
         "Δ = paired difference with the reference, 95% bootstrap CI.", ""]

# ---------- main leagues ----------
full = training(segunda=True).copy()
full["date"] = pd.to_datetime(full["date"]).dt.date
full["neutral"] = full["neutral"].fillna(False).astype(bool)
full = full.sort_values("date", kind="stable").reset_index(drop=True)
outcome = outcome_of(full["home_goals"].to_numpy(), full["away_goals"].to_numpy())
in_sel = full["date"].between(*SEL, inclusive="left").to_numpy()
COMPS = ("LaLiga", "Champions", "Copa")

# choose K and multiplier on 2025/26 (sum of the three competitions' log-loss)
best = None
for k in KS:
    for gd in (False, True):
        d = run_elo(full, k, gd)
        total = 0
        for comp in COMPS:
            msk = in_sel & (full["competition"] == comp).to_numpy()
            th = fit_logit(d[msk], full["neutral"].to_numpy()[msk], outcome[msk])
            p = elo_probs(d[msk], full["neutral"].to_numpy()[msk], th)
            total += -np.log(p[np.arange(msk.sum()), outcome[msk]]).sum()
        if best is None or total < best[0]:
            best = (total, k, gd)
_, K, GD = best
d_all = run_elo(full, K, GD)
lines += [f"Chosen on 2025/26: **K = {K}**, goal-difference multiplier **{'yes' if GD else 'no'}**.", ""]

train_cl, train_copa = training(), training(segunda=True)
LALIGA = {(p.date, p.home, p.away): p for p in predictions(history(), since=SEL[0])}
summary = []
for comp in COMPS:
    msk_c = (full["competition"] == comp).to_numpy()
    sel_m, test_m = msk_c & in_sel, msk_c & full["date"].between(*TEST, inclusive="left").to_numpy()
    neutral = full["neutral"].to_numpy()
    theta = fit_logit(d_all[sel_m], neutral[sel_m], outcome[sel_m])
    parts = {}
    for name, m in (("sel", sel_m), ("test", test_m)):
        rows = full[m]
        actual = list(zip(rows["home_goals"].astype(int), rows["away_goals"].astype(int)))
        p_elo = elo_probs(d_all[m], neutral[m], theta)
        if comp == "LaLiga":
            ps = [LALIGA[(f.date, f.home, f.away)] for f in rows.itertuples()]
            dc = [p.matrix for p in ps]
            prod = []
            for p in ps:
                mg = market_goals_matrix(p.p_market, p.p_over25) if p.p_market and p.p_over25 else None
                prod.append(mg if mg is not None else blend(p.matrix, p.p_market, 0.5))
            has_odds = np.array([p.p_market is not None for p in ps])
        else:
            dc = dc_rows(train_cl if comp == "Champions" else train_copa, comp, rows)
            pm = [implied_probs(f.odds_1, f.odds_x, f.odds_2) for f in rows.itertuples()]
            prod = [blend(m_, p, 0.5) for m_, p in zip(dc, pm)]
            has_odds = np.array([p is not None for p in pm])
        parts[name] = dict(actual=actual, p_elo=p_elo, dc=dc, prod=prod, odds=has_odds)

    # weights chosen on 2025/26 by log-loss (low-noise), then points as a check
    def pick_w(base):
        s = parts["sel"]
        return min(WEIGHTS[1:-1], key=lambda w: metrics(with_elo(s[base], s["p_elo"], w), s["actual"])[0].mean())
    w_dc, w_prod = pick_w("dc"), pick_w("prod")
    t = parts["test"]
    n, n_odds = len(t["actual"]), int(t["odds"].sum())
    ll_dc, pts_dc = metrics(t["dc"], t["actual"])
    ll_elo, pts_elo = metrics(with_elo(t["dc"], t["p_elo"], 1.0), t["actual"])
    ll_mix, pts_mix = metrics(with_elo(t["dc"], t["p_elo"], w_dc), t["actual"])
    ll_prod, pts_prod = metrics(t["prod"], t["actual"])
    ll_pe, pts_pe = metrics(with_elo(t["prod"], t["p_elo"], w_prod), t["actual"])
    lines += [f"## {comp}: 2026/27, {n} matches ({n_odds} with odds); selection 2025/26: {len(parts['sel']['actual'])}", "",
              f"Elo logit chosen on 2025/26: home advantage {theta[0]:.0f} pts, draw width {theta[1]:.2f}, scale {theta[2]:.2f}. "
              f"Elo weight chosen: {w_dc} with Dixon-Coles, {w_prod} with production.", "",
              "| Strategy | Log-loss | Δ log-loss [95% CI] | Pts/match | Δ pts [95% CI] |", "|---|---|---|---|---|",
              f"| Dixon-Coles alone (no odds) | {ll_dc.mean():.4f} | reference | {pts_dc.mean():.3f} | reference |",
              f"| Elo alone | {ll_elo.mean():.4f} | {ci4(ll_elo - ll_dc)} | {pts_elo.mean():.3f} | {ci(pts_elo - pts_dc)} |",
              f"| Dixon-Coles + Elo ({w_dc}) | {ll_mix.mean():.4f} | {ci4(ll_mix - ll_dc)} | {pts_mix.mean():.3f} | {ci(pts_mix - pts_dc)} |",
              f"| **Production (with odds)** | {ll_prod.mean():.4f} | reference | {pts_prod.mean():.3f} | reference |",
              f"| Production + Elo ({w_prod}) | {ll_pe.mean():.4f} | {ci4(ll_pe - ll_prod)} | {pts_pe.mean():.3f} | {ci(pts_pe - pts_prod)} |", ""]
    if comp != "LaLiga" and (~t["odds"]).sum() >= 10:
        no = ~t["odds"]
        lines += [f"Only the {int(no.sum())} matches **without odds** (where production is Dixon-Coles alone): "
                  f"Dixon-Coles + Elo Δ log-loss {ci4((ll_mix - ll_dc)[no])}, Δ pts {ci((pts_mix - pts_dc)[no])}.", ""]
    summary.append((comp, ll_mix - ll_dc, pts_mix - pts_dc, ll_pe - ll_prod, pts_pe - pts_prod))
    print(comp, "done", flush=True)

# ---------- Primera RFEF (Cacereño) ----------
_, rf = rfef_data()
rf = rf.copy()
rf["date"] = pd.to_datetime(rf["date"]).dt.date
rf = rf.sort_values("date", kind="stable").reset_index(drop=True)
rf["neutral"] = False
o_rf = outcome_of(rf["home_goals"].to_numpy(), rf["away_goals"].to_numpy())
preds = {(p.date, p.home, p.away): p for p in predictions(rf, since=date(2025, 10, 13))}
ev = rf[[(f.date, f.home, f.away) in preds for f in rf.itertuples()]]
sel_rf = (ev["date"] < SEL[1]).to_numpy()
best_rf = None
for k in KS:
    for gd in (False, True):
        d = run_elo(rf, k, gd)[ev.index]
        th = fit_logit(d[sel_rf], np.zeros(sel_rf.sum(), bool), o_rf[ev.index][sel_rf])
        p = elo_probs(d[sel_rf], np.zeros(sel_rf.sum(), bool), th)
        ll = -np.log(p[np.arange(sel_rf.sum()), o_rf[ev.index][sel_rf]]).mean()
        if best_rf is None or ll < best_rf[0]:
            best_rf = (ll, k, gd, th)
_, krf, gdrf, th_rf = best_rf
d_rf = run_elo(rf, krf, gdrf)[ev.index]
p_elo_rf = elo_probs(d_rf, np.zeros(len(ev), bool), th_rf)
p_dc_rf = np.array([prob_1x2(preds[(f.date, f.home, f.away)].matrix) for f in ev.itertuples()])
o_ev = o_rf[ev.index]


def rule(p, margin):  # the bar's rule: home side unless the away side is a clear favourite
    return np.where(p[:, 2] - p[:, 0] > margin, 2, 0)


margins = np.arange(-0.1, 0.41, 0.02)
lines += [f"## Primera RFEF group 1 (Cacereño): 2026/27, {(~sel_rf).sum()} matches; selection 2025/26: {sel_rf.sum()}", "",
          f"Own Elo chosen on 2025/26: K = {krf}, goal-difference multiplier {'yes' if gdrf else 'no'}.", "",
          "| Strategy | Log-loss | Δ log-loss [95% CI] | Bar rule hits (1 unless the away side is a clear favourite) |",
          "|---|---|---|---|"]
ll_ref = -np.log(p_dc_rf[~sel_rf][np.arange((~sel_rf).sum()), o_ev[~sel_rf]])
for name, p in (("Dixon-Coles (production)", p_dc_rf), ("Elo", p_elo_rf)) + tuple(
        (f"Dixon-Coles + Elo ({w})", (1 - w) * p_dc_rf + w * p_elo_rf) for w in (0.3, 0.5, 0.7)):
    m = max(margins, key=lambda mg: np.mean(rule(p[sel_rf], mg) == o_ev[sel_rf]))
    hits = np.mean(rule(p[~sel_rf], m) == o_ev[~sel_rf])
    ll = -np.log(p[~sel_rf][np.arange((~sel_rf).sum()), o_ev[~sel_rf]])
    lines.append(f"| {name} | {ll.mean():.4f} | {'reference' if name.startswith('Dixon-Coles (') else ci4(ll - ll_ref)} | "
                 f"{hits:.1%} (margin {m:+.2f} chosen on 2025/26) |")
lines += [f"| Always the home side | – | – | {np.mean(o_ev[~sel_rf] == 0):.1%} |", ""]
OUT.write_text("\n".join(lines) + "\n")
print("\n".join(lines))
