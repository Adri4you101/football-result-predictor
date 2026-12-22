"""Champions League and Copa: does the "1X2 + over/under 2.5" model beat production there too?

Since 2026-12-22 LaLiga uses the score matrix of the market (1X2 + over/under 2.5) when there are goal odds; the
Champions League and Copa kept the Dixon-Coles blend because only ~90 Champions matches had been measured. Here every
finished ESPN match since July 2025 is paired with its BSD event (BSD keeps the odds of finished matches; raw data
cached in data/raw/bsd/odds/, git-ignored) and, on the matches without extra time (where the market model applies),
production (joint Dixon-Coles blended 50/50 with the 1X2, Kicktipp's result) is compared with the market model.
Weekly temporal validation for production, as the backtest. Paired bootstrap; exact-score log-likelihood as the
low-noise metric.

Usage (from the repo root): PYTHONPATH=. .venv/bin/python experiments/knockouts/market_goals.py
Writes docs/research/CUP_MARKET_GOALS.md (aggregates only).
"""
import json
import math
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np

from experiments.knockouts.odds_weight import bsd_odds, ci, one_x_two
from frp.cli import ESPN, training_for
from frp.config import secret
from frp.evaluation import espn_predictions, evaluated_matrix, production_matrix
from frp.kicktipp import best_prediction, points
from frp.model.market import prob_1x2, prob_over25
from frp.sources.bsd import BsdClient, pair
from frp.sources.espn import load

BSD = Path("data/raw/bsd")
OUT = Path("docs/research/CUP_MARKET_GOALS.md")
SINCE = date(2025, 7, 1)
WEIGHT = 0.5


def events(client: BsdClient, comp: str) -> list[dict]:
    """Finished BSD events since SINCE, refreshed once a day (cache in data/raw/bsd/, git-ignored)."""
    path = BSD / f"events_{comp}_since2025.json"
    today = datetime.now(timezone.utc).date()
    if path.exists() and datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).date() == today:
        return json.loads(path.read_text())
    ev = client.events(comp, SINCE, today, status="finished")
    path.write_text(json.dumps(ev))
    return ev


def season(d: date) -> str:
    y = d.year if d.month >= 7 else d.year - 1
    return f"{y}/{str(y + 1)[2:]}"


def scores(m: np.ndarray, actual, extra_time) -> tuple[float, float, float, float]:
    pick = best_prediction(m, max_goals=9 if extra_time else 5)[0]
    h, a = min(actual[0], m.shape[0] - 1), min(actual[1], m.shape[1] - 1)
    k = 0 if actual[0] > actual[1] else 1 if actual[0] == actual[1] else 2
    return (points(pick, actual), math.log(max(m[h, a], 1e-12)), -math.log(max(prob_1x2(m)[k], 1e-12)),
            float(pick == tuple(actual)))


def run(client: BsdClient, comp: str) -> list[str]:
    matches = [m for m in load(ESPN / comp) if m.finished and m.start_utc.date() >= SINCE]
    paired = pair([(m.home, m.away, m.start_utc) for m in matches], events(client, comp))
    preds = espn_predictions(training_for(comp), matches, since=SINCE)
    rows = []
    for p in preds:
        e = paired.get((p.home, p.away))
        if not e or p.extra_time:
            continue
        o = bsd_odds(client, e["id"])
        p.p_market = one_x_two(o)
        p.p_over25 = prob_over25(o.get("over_25_goals"), o.get("under_25_goals"))
        if p.p_market is None or p.p_over25 is None:
            continue
        prod = scores(evaluated_matrix(p, WEIGHT), p.actual, None)
        market = scores(production_matrix(p, WEIGHT), p.actual, None)
        rows.append((season(p.date), prod, market))
    print(f"{comp}: {len(matches)} finished ESPN matches since {SINCE}, {len(paired)} paired with BSD, "
          f"{len(rows)} without extra time and with 1X2 + over/under odds", flush=True)
    out = []
    for label, keep in [("all", lambda s: True)] + [(s, (lambda s0: lambda s: s == s0)(s))
                                                    for s in sorted({r[0] for r in rows})]:
        sel = [r for r in rows if keep(r[0])]
        if len(sel) < 10:
            continue
        prod, market = np.array([r[1] for r in sel]), np.array([r[2] for r in sel])
        d_pts, d_ll = market[:, 0] - prod[:, 0], market[:, 1] - prod[:, 1]
        (plo, phi), (llo, lhi) = ci(d_pts), ci(d_ll)
        out.append(f"| {comp} | {label} | {len(sel)} | {prod[:, 0].mean():.3f} | {market[:, 0].mean():.3f} | "
                   f"{d_pts.mean():+.3f} [{plo:+.3f}; {phi:+.3f}] | {100 * prod[:, 3].mean():.1f} / "
                   f"{100 * market[:, 3].mean():.1f} | {d_ll.mean():+.4f} [{llo:+.4f}; {lhi:+.4f}] | "
                   f"{prod[:, 2].mean():.4f} / {market[:, 2].mean():.4f} |")
    return out


def main():
    client = BsdClient(secret("BZZOIRO_API_KEY"))
    try:
        lines = [l for comp in ("Champions", "Copa") for l in run(client, comp)]
    finally:
        client.close()
    md = ["# Champions League and Copa: market goals model against production (experiment)", "",
          "Generated with `experiments/knockouts/market_goals.py`. Finished ESPN matches since July 2025 paired with "
          "BSD's odds (1X2 and over/under 2.5); only matches without extra time, where the market model would apply. "
          "Production = joint Dixon-Coles blended 50/50 with BSD's 1X2 (weekly temporal validation). BSD's odds of "
          "finished matches are probably the last before kick-off.", "",
          "| Competition | Season | Matches | Production pts/match | Market pts/match | Δ pts/match [95% CI] | "
          "Exact % (prod / market) | Δ exact-score log-lik [95% CI] | 1X2 log-loss (prod / market) |",
          "|---|---|---|---|---|---|---|---|---|", *lines, ""]
    OUT.write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
