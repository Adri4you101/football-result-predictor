"""Do Asian handicap odds give better score probabilities than the 1X2 odds?

Literature (CEPR DP17949; bookmaker-accuracy studies): the Asian handicap (AH) market is among the most efficient,
while the 1X2 draw price is the weakest. co.uk keeps the average AH line and odds (AHh, AvgAHH/AvgAHA) for every
match, so here a Dixon-Coles score matrix is solved from the AH and over/under 2.5 odds instead of the 1X2.

AH pricing: for the home line h, the home bet wins when goal difference + h > 0, is refunded at 0, loses below;
quarter lines split the stake between the two neighbouring half/whole lines. The margin is removed proportionally
between both sides and the matrix must make the home bet fair: P(win)·odds + P(refund) = 1 per stake part.

Variants (weekly walk-forward Dixon-Coles per league since July 2024, ξ = 0.0019, as the other experiments):
  production           — Dixon-Coles blended 50/50 with the 1X2 odds.
  1X2 + O/U            — the trial model (frp.model.market.market_goals_matrix).
  AH + O/U             — λ home, λ away solved from AH and over/under 2.5, ρ fixed at −0.05.
  AH + O/U + 1X2       — least squares on all of them, ρ free.
  production, AH 1X2   — Dixon-Coles blended 50/50 with the 1X2 of the "AH + O/U" matrix.
Paired bootstrap of the difference with production; exact-score log-likelihood as the low-noise metric.

Usage (from the repo root): PYTHONPATH=. .venv/bin/python experiments/asian/compare.py
Writes docs/research/ASIAN_HANDICAP.md (aggregates only).
"""
import math
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

from experiments.closing.compare import scores
from experiments.models.common import bootstrap_ci, season
from experiments.streaks.compare import SINCE, WEIGHT, XI
from frp.model.dixon_coles import fit, lambdas, matrix
from frp.model.market import blend, implied_probs, market_goals_matrix, prob_1x2, prob_over25

RAW = Path("data/raw")
OUT = Path("docs/research/ASIAN_HANDICAP.md")
COLS = {"Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "AvgH", "AvgD", "AvgA", "Avg>2.5", "Avg<2.5",
        "AHh", "AvgAHH", "AvgAHA"}
I, J = np.indices((11, 11))
DIFF = I - J
RHO = -0.05


def load(paths):
    d = pd.concat([pd.read_csv(p, encoding="utf-8-sig", usecols=lambda c: c in COLS) for p in paths], ignore_index=True)
    for c in COLS - set(d.columns):
        d[c] = np.nan
    d = d.dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])
    d["date"] = pd.to_datetime(d["Date"], dayfirst=True).dt.date
    d = d.rename(columns={"HomeTeam": "home", "AwayTeam": "away", "FTHG": "home_goals", "FTAG": "away_goals",
                          "Avg>2.5": "over", "Avg<2.5": "under"})
    d[["home_goals", "away_goals"]] = d[["home_goals", "away_goals"]].astype(int)
    return d.sort_values("date", kind="stable").reset_index(drop=True)


def ah_parts(line: float) -> list[float]:
    """A quarter line is half on each neighbouring half/whole line."""
    q = round(line * 4)
    return [line - 0.25, line + 0.25] if q % 2 else [line]


def ah_value(m: np.ndarray, line: float, odds: float) -> float:
    """Expected return per unit staked on the home side at the given (fair) odds, minus 1."""
    parts = ah_parts(line)
    value = 0.0
    for h in parts:
        x = DIFF + h
        value += (m[x > 1e-9].sum() * odds + m[np.abs(x) < 1e-9].sum()) / len(parts)
    return value - 1.0


def fair_home_odds(oh: float, oa: float) -> float:
    return oh * (1 / oh + 1 / oa)


def ah_matrix(line, oh, oa, p_over, p_1x2=None):
    odds = fair_home_odds(oh, oa)

    def residual(x):
        m = matrix(math.exp(x[0]), math.exp(x[1]), x[2] if p_1x2 is not None else RHO)
        r = [ah_value(m, line, odds), m[(I + J) > 2].sum() - p_over]
        if p_1x2 is not None:
            r += [m[I > J].sum() - p_1x2[0], m[I == J].sum() - p_1x2[1]]
        return np.array(r)

    x0, lo, hi = [math.log(1.5), math.log(1.1)], [-3, -3], [2, 2]
    if p_1x2 is not None:
        x0, lo, hi = x0 + [0.0], lo + [-0.25], hi + [0.25]
    r = least_squares(residual, x0=x0, bounds=(lo, hi), xtol=1e-10, ftol=1e-10)
    return matrix(math.exp(r.x[0]), math.exp(r.x[1]), r.x[2] if p_1x2 is not None else RHO)


NAMES = ("production", "1X2 + O/U", "AH + O/U", "AH + O/U + 1X2", "production, AH 1X2")


def run_league(d):
    need = ["AvgH", "AvgD", "AvgA", "over", "under", "AHh", "AvgAHH", "AvgAHA"]
    target = d[(d["date"] >= SINCE) & d[need].notna().all(axis=1)]
    rows, out = [], {k: [] for k in NAMES}
    for monday, week in target.groupby(target["date"].map(lambda x: x - timedelta(days=x.weekday())), sort=True):
        model = fit(d, ref_date=monday, xi=XI)
        for r in week.itertuples():
            if r.home not in model.attack or r.away not in model.attack:
                continue
            p = implied_probs(r.AvgH, r.AvgD, r.AvgA)
            po = prob_over25(r.over, r.under)
            if p is None or po is None or min(r.AvgAHH, r.AvgAHA) <= 1.0:
                continue
            dc = matrix(*lambdas(model, r.home, r.away), model.rho)
            ah = ah_matrix(float(r.AHh), r.AvgAHH, r.AvgAHA, po)
            out["production"].append(blend(dc, p, WEIGHT))
            out["1X2 + O/U"].append(market_goals_matrix(p, po))
            out["AH + O/U"].append(ah)
            out["AH + O/U + 1X2"].append(ah_matrix(float(r.AHh), r.AvgAHH, r.AvgAHA, po, p))
            out["production, AH 1X2"].append(blend(dc, prob_1x2(ah), WEIGHT))
            rows.append(r.Index)
    return d.loc[rows], {k: np.array(v) for k, v in out.items()}


def main():
    files = {"SP1": sorted(RAW.glob("SP1_*.csv"))}
    for p in sorted((RAW / "europe").glob("*.csv")):
        files.setdefault(p.stem.split("_")[0], []).append(p)
    parts = []
    for lg, paths in files.items():
        m, mats = run_league(load(paths))
        parts.append((m.assign(league=lg, season=m["date"].map(season)), mats))
        print(lg, len(m), flush=True)
    matches = pd.concat([p[0] for p in parts], ignore_index=True)
    variants = {k: np.concatenate([p[1][k] for p in parts]) for k in NAMES}
    actual = matches[["home_goals", "away_goals"]].to_numpy()
    s = {k: scores(v, actual) for k, v in variants.items()}
    groups = {"all leagues, all seasons": np.ones(len(matches), bool),
              "LaLiga": (matches.league == "SP1").to_numpy(), "Premier League": (matches.league == "E0").to_numpy()}
    for se in sorted(matches.season.unique()):
        groups[f"all leagues, {se}"] = (matches.season == se).to_numpy()
    lines = ["| Group | Matches | Variant | Pts/match | Δ pts/match vs production [95% CI] | Exact % | "
             "Δ exact-score log-lik [95% CI] | 1X2 log-loss |", "|---|---|---|---|---|---|---|---|"]
    for g, mask in groups.items():
        for k in NAMES:
            dp = s[k]["pts"][mask] - s["production"]["pts"][mask]
            dl = s[k]["loglik"][mask] - s["production"]["loglik"][mask]
            cp, cl = bootstrap_ci(dp), bootstrap_ci(dl)
            ci_p = "—" if k == "production" else f"{dp.mean():+.3f} [{cp[0]:+.3f}; {cp[1]:+.3f}]"
            ci_l = "—" if k == "production" else f"{dl.mean():+.4f} [{cl[0]:+.4f}; {cl[1]:+.4f}]"
            lines.append(f"| {g} | {mask.sum()} | {k} | {s[k]['pts'][mask].mean():.3f} | {ci_p} | "
                         f"{100 * s[k]['exact'][mask].mean():.1f} | {ci_l} | {s[k]['logloss'][mask].mean():.4f} |")
    md = ["# Asian handicap odds in the prediction (experiment)", "",
          "Generated with `experiments/asian/compare.py`. LaLiga, Segunda and 10 European co.uk leagues since July "
          "2024, early average odds (Friday), weekly walk-forward Dixon-Coles for production.", "", *lines, ""]
    OUT.write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
