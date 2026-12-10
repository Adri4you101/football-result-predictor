"""Comparison of goal models for LaLiga with temporal validation (walk-forward).

Usage (from the repo root):
    PYTHONPATH=. .venv/bin/python experiments/models/compare.py          # uses the cache if it exists
    PYTHONPATH=. .venv/bin/python experiments/models/compare.py --redo   # refits everything (~minutes)

Each week (Monday) each model is fitted ONLY with matches before that Monday and that week's matches are
predicted. Hyperparameters (time ξ, weight against the market) chosen in 2025/26; out-of-sample
measurement in 2026/27 (and, as a control, 2024/25). Writes the tables to experiments/models/results/
and prints the summary.
"""
import argparse
import json
import pickle
import sys
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from experiments.models import base, bivariate, common, dixon_coles, market, negative_binomial, sarimax  # noqa: E402
from frp.kicktipp import points  # noqa: E402
from frp.model.market import blend  # noqa: E402

RESULTS = Path(__file__).resolve().parent / "results"
SINCE = date(2024, 7, 1)
SELECTION, TEST, CONTROL = "2025/26", "2026/27", "2024/25"
XIS = (0.001, 0.0019, 0.003)
WEIGHTS = tuple(i / 10 for i in range(11))
PRODUCTION_WEIGHT, PRODUCTION_XI = 0.5, 0.0019
N = common.MAX_GOALS + 1

# ---------------------------------------------------------------- fast prediction
# Same as frp.kicktipp.best_prediction (same 0..5 candidates and same tie-break), vectorised.
_CANDIDATES = [(i, j) for i in range(6) for j in range(6)]
_TABLES = np.array([[[points(c, (x, y)) for y in range(N)] for x in range(N)] for c in _CANDIDATES], dtype=float)


def predictions(matrices: np.ndarray) -> np.ndarray:
    ep = np.round(np.einsum("cxy,nxy->nc", _TABLES, matrices), 9)
    prob = np.round(matrices[:, :6, :6].reshape(len(matrices), -1), 12)
    total = np.array([i + j for i, j in _CANDIDATES])
    home = np.array([i for i, _ in _CANDIDATES])
    out = np.empty((len(matrices), 2), dtype=int)
    for k in range(len(matrices)):
        order = np.lexsort((home, total, -prob[k], -ep[k]))
        out[k] = _CANDIDATES[order[0]]
    return out


def probs_1x2(matrices: np.ndarray) -> np.ndarray:
    i, j = np.indices((N, N))
    return np.stack([matrices[:, i > j].sum(1), matrices[:, i == j].sum(1), matrices[:, i < j].sum(1)], axis=1)


# ---------------------------------------------------------------- walk-forward

FAMILIES = {
    "base": lambda df, monday, week: base.fit(df, monday),
    **{f"dc_{xi}": (lambda xi: lambda df, monday, week: dixon_coles.fit(df, monday, xi=xi))(xi) for xi in XIS},
    **{f"bp_{xi}": (lambda xi: lambda df, monday, week: bivariate.fit(df, monday, xi=xi))(xi) for xi in XIS},
    **{f"nb_{xi}": (lambda xi: lambda df, monday, week: negative_binomial.fit(df, monday, xi=xi))(xi) for xi in XIS},
    "sarimax": lambda df, monday, week: sarimax.fit(df, monday, set(week["home"]) | set(week["away"])),
}


def walk_forward(matches: pd.DataFrame) -> dict:
    target = matches[matches["date"] >= SINCE].reset_index(drop=True)
    weeks = target.groupby(target["date"].map(common.monday), sort=True)
    matrices = {k: [] for k in FAMILIES}
    times = {k: [] for k in FAMILIES}
    for n, (monday, week) in enumerate(weeks):
        for k, fit in FAMILIES.items():
            t = time.perf_counter()
            model = fit(matches, monday, week)
            times[k].append(time.perf_counter() - t)
            matrices[k].extend(model.matrix(f) for f in week.itertuples())
        print(f"\rweek {n + 1}/{weeks.ngroups} ({monday})", end="", file=sys.stderr)
    print(file=sys.stderr)
    t = time.perf_counter()
    m_goals = [market.goals_matrix(f) for f in target.itertuples()]
    times["market_goals"] = [(time.perf_counter() - t) / len(target)]
    return {"matches": target, "matrices": {k: np.array(v) for k, v in matrices.items()},
            "market_goals": np.array(m_goals), "times": times}


# ---------------------------------------------------------------- strategies

def with_market_1x2(m: np.ndarray, matches: pd.DataFrame, weight: float) -> np.ndarray:
    return np.array([blend(mi, market.p1x2(f), weight) for mi, f in zip(m, matches.itertuples())])


def with_market_goals(m: np.ndarray, m_goals: np.ndarray, weight: float) -> np.ndarray:
    out = weight * m + (1 - weight) * m_goals
    return out / out.sum(axis=(1, 2), keepdims=True)


@dataclass
class Row:
    name: str
    points: np.ndarray  # per match
    hit: float
    exact: float
    log_loss: float
    rps: float
    ll_match: np.ndarray


def measure(name: str, m: np.ndarray, actuals: np.ndarray) -> Row:
    picks = predictions(m)
    p = probs_1x2(m)
    pts = common.points_per_match(picks, actuals)
    sign_p = np.sign(picks[:, 0] - picks[:, 1])
    sign_a = np.sign(actuals[:, 0] - actuals[:, 1])
    ll = np.array([common.log_loss(pi, r) for pi, r in zip(p, actuals)])
    return Row(name, pts, float((sign_p == sign_a).mean()), float((picks == actuals).all(1).mean()),
               float(ll.mean()), float(np.mean([common.rps(pi, r) for pi, r in zip(p, actuals)])), ll)


def choose(m: np.ndarray, blender, actuals: np.ndarray) -> tuple[float, dict[float, Row]]:
    """Model weight against the market by points/match (tie-break: log-loss), as in production."""
    res = {w: measure(str(w), blender(m, w), actuals) for w in WEIGHTS}
    best = max(WEIGHTS, key=lambda w: (round(res[w].points.mean(), 9), -res[w].log_loss))
    return best, res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--redo", action="store_true")
    args = ap.parse_args()
    RESULTS.mkdir(exist_ok=True)
    cache = RESULTS / "walk_forward.pkl"
    if args.redo or not cache.exists():
        data = walk_forward(common.load())
        cache.write_bytes(pickle.dumps(data))
    data = pickle.loads(cache.read_bytes())
    matches, M, m_goals = data["matches"], data["matrices"], data["market_goals"]
    seasons = matches["date"].map(common.season).to_numpy()
    actuals = matches[["home_goals", "away_goals"]].to_numpy()
    sel = seasons == SELECTION

    # 1) ξ of each family by 1X2 log-loss of the model alone in 2025/26 (more stable than points)
    chosen_xi, xi_table = {}, []
    for fam in ("dc", "bp", "nb"):
        ll = {xi: measure("", M[f"{fam}_{xi}"][sel], actuals[sel]) for xi in XIS}
        chosen_xi[fam] = min(XIS, key=lambda xi: ll[xi].log_loss)
        xi_table += [(fam, xi, ll[xi].log_loss, ll[xi].rps, ll[xi].points.mean()) for xi in XIS]
    base_m = {
        "Baseline: mean-rate Poisson": M["base"],
        "Dixon-Coles (production, ξ=0.0019)": M[f"dc_{PRODUCTION_XI}"],
        "Bivariate Poisson": M[f"bp_{chosen_xi['bp']}"],
        "Negative binomial": M[f"nb_{chosen_xi['nb']}"],
        "SARIMAX (goal series per team)": M["sarimax"],
    }
    if chosen_xi["dc"] != PRODUCTION_XI:
        base_m[f"Dixon-Coles (ξ={chosen_xi['dc']})"] = M[f"dc_{chosen_xi['dc']}"]
    base_m["Ensemble DC + bivariate + NB (mean)"] = (M[f"dc_{chosen_xi['dc']}"] + M[f"bp_{chosen_xi['bp']}"]
                                                     + M[f"nb_{chosen_xi['nb']}"]) / 3

    strategies: dict[str, np.ndarray] = {}
    chosen_weights = {}
    for name, m in base_m.items():
        strategies[f"{name} — alone"] = m
        if name.startswith("Baseline"):
            continue
        w1, _ = choose(m[sel], lambda mm, w: with_market_1x2(mm, matches[sel], w), actuals[sel])
        w2, _ = choose(m[sel], lambda mm, w: with_market_goals(mm, m_goals[sel], w), actuals[sel])
        chosen_weights[name] = (w1, w2)
        if not (name.startswith("Dixon-Coles (production") and w1 == PRODUCTION_WEIGHT):  # it would be the production row
            strategies[f"{name} + market 1X2 (model weight {w1:.1f})"] = with_market_1x2(m, matches, w1)
        strategies[f"{name} + market 1X2 and goals (model weight {w2:.1f})"] = with_market_goals(m, m_goals, w2)
    production = f"PRODUCTION: Dixon-Coles + market 1X2, weight {PRODUCTION_WEIGHT:.1f}"
    strategies[production] = with_market_1x2(M[f"dc_{PRODUCTION_XI}"], matches, PRODUCTION_WEIGHT)
    strategies["Market 1X2 alone (mean-rate Poisson shape)"] = with_market_1x2(M["base"], matches, 0.0)
    strategies["Market 1X2 alone (Dixon-Coles shape, = current weight 0)"] = with_market_1x2(M[f"dc_{PRODUCTION_XI}"], matches, 0.0)
    strategies["Market 1X2 and goals (over/under 2.5) alone"] = m_goals

    report = {"xi": chosen_xi, "xi_table": xi_table, "weights": chosen_weights, "n": {}, "tables": {},
              "times": {k: float(np.median(v)) for k, v in data["times"].items()}}
    periods = ((SELECTION, sel), (TEST, seasons == TEST), (CONTROL, seasons == CONTROL),
               (f"{CONTROL} + {TEST}", (seasons == TEST) | (seasons == CONTROL)),
               ("all three seasons", np.ones(len(seasons), dtype=bool)))
    for period_name, mask in periods:
        rows = {k: measure(k, m[mask], actuals[mask]) for k, m in strategies.items()}
        ref, ref_ll = rows[production].points, rows[production].ll_match
        table = []
        for k, f in sorted(rows.items(), key=lambda kv: -kv[1].points.mean()):
            lo, hi = common.bootstrap_ci(f.points)
            d = f.points - ref
            dlo, dhi = common.bootstrap_ci(d)
            dll = f.ll_match - ref_ll
            table.append({"strategy": k, "points": f.points.mean(), "ci": (lo, hi), "diff": d.mean(), "ci_diff": (dlo, dhi),
                          "hit": f.hit, "exact": f.exact, "log_loss": f.log_loss, "rps": f.rps,
                          "diff_ll": dll.mean(), "ci_diff_ll": common.bootstrap_ci(dll)})
        report["tables"][period_name] = table
        report["n"][period_name] = int(mask.sum())
    (RESULTS / "results.json").write_text(json.dumps(report, indent=1, ensure_ascii=False, default=float))
    for period_name, table in report["tables"].items():
        print(f"\n== {period_name} ({report['n'][period_name]} matches) ==")
        for t in table:
            print(f"{t['points']:.3f} [{t['ci'][0]:.2f}-{t['ci'][1]:.2f}] diff {t['diff']:+.3f} [{t['ci_diff'][0]:+.2f},{t['ci_diff'][1]:+.2f}] "
                  f"1X2 {t['hit']:.1%} ex {t['exact']:.1%} ll {t['log_loss']:.3f} (diff {t['diff_ll']:+.3f} "
                  f"[{t['ci_diff_ll'][0]:+.3f},{t['ci_diff_ll'][1]:+.3f}]) rps {t['rps']:.4f}  {t['strategy']}")
    print("\nchosen ξ:", chosen_xi, "\nweights (1X2, 1X2+goals):", chosen_weights, "\ntimes (s):", report["times"])

    # Which scores each strategy predicts (explains where the points come from)
    print("\nMost frequent predictions per season:")
    for k in (production, "Market 1X2 alone (Dixon-Coles shape, = current weight 0)", "Market 1X2 and goals (over/under 2.5) alone"):
        for period_name, mask in periods[:3]:
            picks = predictions(strategies[k][mask])
            count = pd.Series([f"{i}-{j}" for i, j in picks]).value_counts(normalize=True).head(6)
            print(f"  {period_name} {k[:40]:40s} " + ", ".join(f"{m} {p:.0%}" for m, p in count.items()))
    goals = pd.DataFrame({"season": seasons, "goals": actuals.sum(1), "draw": actuals[:, 0] == actuals[:, 1]})
    print("\nActual goals per match and draws:\n", goals.groupby("season").mean().round(3))

    # Parameters fitted at the start of the test season (do they add anything to the Poisson?)
    hist = common.load()
    cutoff = date(2026, 7, 6)
    bp = bivariate.fit(hist, cutoff)
    nb = negative_binomial.fit(hist, cutoff)
    dc = dixon_coles.fit(hist, cutoff)
    print(f"\nAt {cutoff}: bivariate λ3 = {bp.lambda3:.4f}; negative binomial α = {nb.alpha:.5f}; Dixon-Coles ρ = {dc.model.rho:.3f}")


if __name__ == "__main__":
    main()
