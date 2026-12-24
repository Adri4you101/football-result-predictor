"""The pool rivals' likely picks for each upcoming match, guessed from what they picked before in LaLiga matches with
the closest odds (the planner's model in `frp.pool`). Measured on LaLiga matchdays 1-17 of 2026/27, each matchday
guessed only from the earlier ones: the exact score right ~40% (AntiVini), ~48% (ElJeQuEeE), ~36% (RealMarfil);
the 1X2 right 73-87%.

Adrián decided (2026-12-24) that these guesses may go on the public website under the pool's nicknames, or under
the aliases in the private pool_pairs.json ("aliases": {"nickname": "alias"}). The rivals' real picks
(pool_picks.csv) stay private, and our pair's picks are never written here.
"""
from collections import Counter
from pathlib import Path

import numpy as np

from frp import pool

TOP = 2


def likely(model: pool.RivalPicks, p1x2, k: int = pool.NEIGHBOURS) -> dict[str, list[tuple[str, float]]]:
    """Each rival's most common picks (at most TOP, with their share) in the k past matches with the closest odds."""
    dist = np.hypot(model.probs[:, 0] - p1x2[0], model.probs[:, 1] - p1x2[2])
    near = np.argsort(dist, kind="stable")[:k]
    out = {}
    for j, name in enumerate(model.rivals):
        seen = [f"{h}-{a}" for h, a in model.picks[near, j] if h >= 0]
        if not seen:
            continue
        counts = Counter(seen)  # ties keep the order of the closest match first
        out[name] = [(s, c / len(seen)) for s, c in counts.most_common(TOP)]
    return out


def _names(pairs: dict) -> dict[str, str]:
    return pairs.get("aliases", {})


def annotate(data: dict, model: pool.RivalPicks, pairs: dict, k: int = pool.NEIGHBOURS) -> int:
    """Writes "rivals" into each 90' match with odds of a website JSON (removes an old one elsewhere)."""
    alias = _names(pairs)
    us = set(pairs["us"])
    order = [p for v in pairs["rivals"].values() for p in v if p not in us]
    n = 0
    for m in data.get("matches", []):
        m.pop("rivals", None)
        prob = m.get("prob")
        if not prob or str(m.get("scored_after", 90)) not in ("None", "90"):
            continue
        guess = likely(model, (prob["1"], prob["X"], prob["2"]), k)
        rows = [{"name": alias.get(p, p), "picks": [{"score": s, "share": round(f, 2)} for s, f in guess[p]]}
                for p in order if p in guess]
        if rows:
            m["rivals"] = rows
            n += 1
    return n


def update(paths: list[Path], laliga=None, picks_path: Path = pool.PICKS, pairs_path: Path = pool.PAIRS) -> int:
    """Annotates the website JSONs in place; without the private pool data it does nothing. Returns the matches."""
    import json

    from frp.prediction import write_json_atomic
    if not (Path(picks_path).exists() and Path(pairs_path).exists()):
        return 0
    pairs = pool.load_pairs(pairs_path)
    if laliga is None:
        from frp.cli import history
        laliga = history()
    players = [p for v in pairs["rivals"].values() for p in v]
    model = pool.rival_model(pool.load_picks(picks_path), laliga, players)
    n = 0
    for path in paths:
        if not Path(path).exists():
            continue
        data = json.loads(Path(path).read_text())
        n += annotate(data, model, pairs)
        write_json_atomic(data, Path(path))
    return n


def lines(guess: dict[str, list[tuple[str, float]]], alias: dict[str, str]) -> str:
    """One Telegram line: "Rivals (likely): AntiVini 2-1 (or 1-0) · ElJeQuEeE 2-1"."""
    part = lambda name, ps: f"{alias.get(name, name)} {ps[0][0]}" + (f" (or {ps[1][0]})" if len(ps) > 1 else "")  # noqa: E731
    return "Rivals (likely): " + " · ".join(part(n, ps) for n, ps in guess.items())
