"""Champions League (and Copa) model/odds weight with BSD's odds of finished 2026/27 matches.

Until now the Champions League and Copa inherit LaLiga's weight (0.5) because ESPN deletes past odds. BSD keeps
them, so here every finished 2026/27 ESPN match is paired with its BSD event, the odds are fetched once (cached in
data/raw/bsd/odds/, git-ignored: BSD's licence doesn't allow redistributing raw data) and the weights 0 … 1 are
evaluated with weekly temporal validation, like the production backtest.

Bonus: on LaLiga matches with both, BSD's implied 1X2 against co.uk's.

Usage (from the repo root): PYTHONPATH=. .venv/bin/python experiments/knockouts/odds_weight.py
"""
import json
import math
from datetime import date, datetime
from pathlib import Path

import numpy as np

from frp.cli import ESPN, history, training
from frp.config import secret
from frp.evaluation import espn_predictions, evaluated_matrix
from frp.kicktipp import best_prediction, points
from frp.model.market import implied_probs, prob_1x2
from frp.sources.bsd import SIMILARITY_THRESHOLD, BsdClient, pair, similarity
from frp.sources.espn import load

BSD = Path("data/raw/bsd")
CACHE = BSD / "odds"
SINCE = date(2026, 7, 1)
WEIGHTS = tuple(i / 10 for i in range(11))
CURRENT = 0.5


def bsd_events(comp: str) -> list[dict]:
    path = BSD / f"events_{comp}.json"
    return json.loads(path.read_text()) if path.exists() else []


def bsd_odds(client: BsdClient, event_id: int) -> dict:
    path = CACHE / f"{event_id}.json"
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(client.odds(event_id)))
    return json.loads(path.read_text())


def one_x_two(o: dict):
    return implied_probs(o.get("home_win"), o.get("draw"), o.get("away_win"))


def ci(values: np.ndarray, n: int = 5000, seed: int = 0) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    means = values[rng.integers(0, len(values), (n, len(values)))].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def per_match(preds, weight: float):
    pts, ll, hit = [], [], []
    for p in preds:
        m = evaluated_matrix(p, weight)
        pick = best_prediction(m, max_goals=9 if p.extra_time else 5)[0]
        pr = prob_1x2(m)
        a = p.actual
        k = 0 if a[0] > a[1] else 1 if a[0] == a[1] else 2
        pts.append(points(pick, a))
        ll.append(-math.log(max(pr[k], 1e-12)))
        hit.append((pick[0] > pick[1]) - (pick[0] < pick[1]) == (a[0] > a[1]) - (a[0] < a[1]))
    return np.array(pts, float), np.array(ll), np.array(hit, float)


def weight_table(name: str, preds) -> None:
    print(f"\n## {name}: {len(preds)} matches with BSD odds\n")
    print("| Model weight | Points/match | 1X2 | 1X2 log-loss | Δ log-loss vs 0.5 [95% CI] | Δ points vs 0.5 [95% CI] |")
    print("|---|---|---|---|---|---|")
    base_pts, base_ll, _ = per_match(preds, CURRENT)
    for w in WEIGHTS:
        pts, ll, hit = per_match(preds, w)
        dll, dpts = ll - base_ll, pts - base_pts
        lo, hi = ci(dll)
        plo, phi = ci(dpts)
        print(f"| {w:.1f} | {pts.mean():.3f} | {hit.mean():.1%} | {ll.mean():.4f} | "
              f"{dll.mean():+.4f} [{lo:+.4f}, {hi:+.4f}] | {dpts.mean():+.3f} [{plo:+.2f}, {phi:+.2f}] |")


def espn_with_bsd_odds(client: BsdClient, comp: str, train):
    matches = [m for m in load(ESPN / comp) if m.finished and m.start_utc.date() >= SINCE]
    paired = pair([(m.home, m.away, m.start_utc) for m in matches], bsd_events(comp))
    preds = espn_predictions(train, matches, since=SINCE)
    out = []
    for p in preds:
        e = paired.get((p.home, p.away))
        probs = one_x_two(bsd_odds(client, e["id"])) if e else None
        if probs:
            p.p_market = probs
            out.append(p)
    print(f"{comp}: {len(matches)} finished ESPN matches since {SINCE}, {len(paired)} paired with BSD, "
          f"{len(out)} with valid BSD odds")
    return out


def _find_event(events: list[dict], home: str, away: str, day: date) -> dict | None:
    """co.uk has no kick-off time: BSD event within ±1 day whose names are most similar."""
    best, score = None, 0.0
    for e in events:
        if abs((datetime.fromisoformat(e["event_date"]).date() - day).days) > 1:
            continue
        s = min(similarity(home, e["home_team"]), similarity(away, e["away_team"]))
        if s > score:
            best, score = e, s
    return best if score >= SIMILARITY_THRESHOLD else None


def laliga_bsd_vs_couk(client: BsdClient) -> None:
    hist = history()
    hist = hist[hist["date"] >= SINCE]
    events = bsd_events("LaLiga")
    rows = []
    for f in hist.itertuples():
        e = _find_event(events, f.home, f.away, f.date)
        couk = implied_probs(f.odds_1, f.odds_x, f.odds_2)
        bsd = one_x_two(bsd_odds(client, e["id"])) if e else None
        if couk and bsd:
            k = 0 if f.home_goals > f.away_goals else 1 if f.home_goals == f.away_goals else 2
            rows.append((-math.log(couk[k]), -math.log(bsd[k])))
    if not rows:
        print("\nLaLiga: no matches with both odds")
        return
    a = np.array(rows)
    d = a[:, 1] - a[:, 0]
    lo, hi = ci(d)
    print(f"\n## LaLiga: BSD against co.uk (`Avg`) 1X2, {len(a)} matches with both\n")
    print(f"1X2 log-loss: co.uk {a[:, 0].mean():.4f}, BSD {a[:, 1].mean():.4f}; "
          f"difference BSD − co.uk {d.mean():+.4f} [{lo:+.4f}, {hi:+.4f}]")


def main():
    client = BsdClient(secret("BZZOIRO_API_KEY"))
    train = training()
    for comp in ("Champions", "Copa"):
        preds = espn_with_bsd_odds(client, comp, train)
        if len(preds) >= 20:
            weight_table(comp, preds)
    laliga_bsd_vs_couk(client)


if __name__ == "__main__":
    main()
