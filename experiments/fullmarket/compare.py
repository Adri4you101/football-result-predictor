"""Does using every goal market BSD offers predict exact scores better?

BSD gives, per match, 1X2, over/under 1.5 / 2.5 / 3.5 and both-teams-to-score odds (also for finished matches).
Parameter-free score matrices (Dixon-Coles λ home, λ away, ρ fitted to the de-margined market):
  1x2      — only P(1), P(2) (ρ = 0).
  1x2+ou25 — production since 2026-12-22: P(1), P(2), P(over 2.5), exact fit.
  1x2+ou   — P(1), P(X), P(2), P(over 1.5 / 2.5 / 3.5), least squares.
  1x2+ou25+btts — P(1), P(X), P(2), P(over 2.5), P(both score), least squares.
  full     — P(1), P(X), P(2), P(over 1.5), P(over 2.5), P(over 3.5), P(both score), least squares.
  full+draw — as full, with a 4th parameter that scales every draw (more targets allow a freer shape).
Measured on every finished match of this season with odds (Premier League, LaLiga, Serie A, Bundesliga, Ligue 1,
Champions League): Kicktipp points of the expected-points pick and the log-likelihood of the exact score (much less
noisy than points). Paired bootstrap against 1x2.

Usage (from the repo root): PYTHONPATH=. .venv/bin/python experiments/fullmarket/compare.py [--download]
BSD data is cached in data/raw/bsd/market/ (licence: internal use only, never versioned). Writes
docs/research/FULL_MARKET.md (aggregates only).
"""
import json
import math
import sys
from datetime import date
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from experiments.models.common import bootstrap_ci
from experiments.streaks.compare import predictions
from frp.config import secret
from frp.kicktipp import points
from frp.model.dixon_coles import matrix

CACHE = Path("data/raw/bsd/market")
OUT = Path("docs/research/FULL_MARKET.md")
LEAGUES = {"Premier League": 1, "LaLiga": 3, "Serie A": 4, "Bundesliga": 5, "Ligue 1": 6, "Champions League": 7}
SEASON_START, TODAY = date(2026, 7, 1), date.today()
I, J = np.indices((11, 11))
NAMES = ["1x2", "1x2+ou25", "1x2+ou", "1x2+ou25+btts", "full", "full+draw"]


def download():
    from frp.sources.bsd import LEAGUES as BSD_LEAGUES, BsdClient
    c = BsdClient(secret("BZZOIRO_API_KEY"))
    CACHE.mkdir(parents=True, exist_ok=True)
    for name, lid in LEAGUES.items():
        BSD_LEAGUES[name] = lid
        events = [e for e in c.events(name, SEASON_START, TODAY, status="finished")
                  if e.get("home_score") is not None and not e.get("extra_time_score")]
        kept = []
        for e in events:
            f = CACHE / f"{e['id']}.json"
            if not f.exists():
                f.write_text(json.dumps(c.odds(e["id"]) or {}))
            kept.append({"id": e["id"], "league": name, "hs": e["home_score"], "as": e["away_score"]})
        (CACHE / f"events_{lid}.json").write_text(json.dumps(kept))
        print(name, len(kept), flush=True)


def fair(a, b):
    if not (a and b and a > 1 and b > 1):
        return None
    return (1 / a) / (1 / a + 1 / b)


def targets(o):
    try:
        inv = [1 / o["home_win"], 1 / o["draw"], 1 / o["away_win"]]
    except (KeyError, TypeError, ZeroDivisionError):
        return None
    p1x2 = [x / sum(inv) for x in inv]
    ou = {k: fair(o.get(f"over_{k}_goals"), o.get(f"under_{k}_goals")) for k in ("15", "25", "35")}
    btts = fair(o.get("btts_yes"), o.get("btts_no"))
    return p1x2, ou, btts


def _shape(x):
    m = matrix(math.exp(x[0]), math.exp(x[1]), x[2])
    if len(x) == 4:  # draw scale
        m = m * np.where(I == J, math.exp(x[3]), 1.0)
        m = m / m.sum()
    return m


def fit(features, draw=False):
    def residual(x):
        m = _shape(x)
        return np.array([f(m) - t for f, t in features])
    lo, hi = [-3, -3, -0.25] + ([-0.7] if draw else []), [2, 2, 0.25] + ([0.7] if draw else [])
    r = least_squares(residual, x0=[0.4, 0.1, 0.0] + ([0.0] if draw else []), bounds=(lo, hi), xtol=1e-10, ftol=1e-10)
    return _shape(r.x)


def models(t):
    p1x2, ou, btts = t
    win = lambda m: m[I > J].sum()  # noqa: E731
    draw = lambda m: m[I == J].sum()  # noqa: E731
    loss = lambda m: m[I < J].sum()  # noqa: E731
    over = lambda k: (lambda m: m[(I + J) > k].sum())  # noqa: E731
    both = lambda m: m[1:, 1:].sum()  # noqa: E731
    out = {"1x2": fit([(win, p1x2[0]), (loss, p1x2[2]), (lambda m: 0.0, 0.0)])}
    if ou["25"] is not None:
        out["1x2+ou25"] = fit([(win, p1x2[0]), (loss, p1x2[2]), (over(2), ou["25"])])
    base = [(win, p1x2[0]), (draw, p1x2[1]), (loss, p1x2[2])]
    ous = [(over(int(k[0])), v) for k, v in ou.items() if v is not None]
    if len(ous) == 3 and btts is not None and ou["25"] is not None:
        out["1x2+ou"] = fit(base + ous)
        out["1x2+ou25+btts"] = fit(base + [(over(2), ou["25"]), (both, btts)])
        out["full"] = fit(base + ous + [(both, btts)])
        out["full+draw"] = fit(base + ous + [(both, btts)], draw=True)
    return out


def main():
    if "--download" in sys.argv:
        download()
    rows = []
    for lid in LEAGUES.values():
        for e in json.loads((CACHE / f"events_{lid}.json").read_text()):
            t = targets(json.loads((CACHE / f"{e['id']}.json").read_text()))
            if t is None:
                continue
            ms = models(t)
            if len(ms) == len(NAMES):
                rows.append((e["league"], (e["hs"], e["as"]), ms))
    names, ref = NAMES, "1x2+ou25"
    leagues = np.array([r[0] for r in rows])
    actual = np.array([r[1] for r in rows])
    res = {}
    for n in names:
        mats = np.array([r[2][n] for r in rows])
        picks = predictions(mats)
        pts = np.array([points((int(p[0]), int(p[1])), (int(a[0]), int(a[1]))) for p, a in zip(picks, actual)], float)
        ll = np.log(np.maximum(mats[np.arange(len(rows)), np.minimum(actual[:, 0], 10), np.minimum(actual[:, 1], 10)], 1e-12))
        exact = (picks == actual).all(axis=1).astype(float)
        res[n] = (pts, ll, exact)
    groups = {"all": np.ones(len(rows), bool), **{lg: leagues == lg for lg in LEAGUES}}
    lines = [f"| Group | Matches | Model | Pts/match | Exact % | Δ pts vs {ref} [95% CI] | Δ exact-score log-lik vs {ref} [95% CI] |",
             "|---|---|---|---|---|---|---|"]
    for g, mask in groups.items():
        for n in names:
            pts, ll, ex = res[n]
            if n == ref:
                dp = dl = "—"
            else:
                d1 = pts[mask] - res[ref][0][mask]
                d2 = ll[mask] - res[ref][1][mask]
                a, b = bootstrap_ci(d1)
                c, e = bootstrap_ci(d2)
                dp, dl = f"{d1.mean():+.3f} [{a:+.3f}; {b:+.3f}]", f"{d2.mean():+.4f} [{c:+.4f}; {e:+.4f}]"
            lines.append(f"| {g} | {mask.sum()} | {n} | {pts[mask].mean():.3f} | {ex[mask].mean():.1%} | {dp} | {dl} |")
    md = ["# Every goal market in the score matrix (experiment)", "",
          f"Generated with `experiments/fullmarket/compare.py` on {TODAY}: BSD odds of every finished match of 2026/27",
          "so far. The reference is production (1x2+ou25, since 2026-12-22).",
          "Positive log-likelihood difference = gives more probability to the scores that actually happened.", "", *lines, ""]
    OUT.write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
