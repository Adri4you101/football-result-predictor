"""Probability of winning the pairs pool, and the picks for the pair that maximise it.

Everything about the pool's players is private: their past picks (`data/private/pool_picks.csv`, one row per match and
player, transcribed from Kicktipp) and who plays with whom (`data/private/pool_pairs.json`). This module only reads
them; the output goes to the terminal or to Telegram, never to the website or the public Actions logs.

How it works (Monte Carlo, the same random draws for every option compared):
1. Standings: the sum of each player's points in `pool_picks.csv` (it matches Kicktipp's totals).
2. Rest of the season: each remaining match is a past match drawn at random with the points that all the players
   got in it, so the players' real habits, and how often they agree with each other, carry over.
3. The matchday to play: results drawn from our model's score matrix; rivals' picks drawn from what they picked in
   the past LaLiga matches whose odds were most alike (all the rivals from the same past match, so they stay
   correlated); our pair's two picks are chosen among each match's best scores by expected points to maximise
   P(our pair finishes first). A pick only replaces the expected-points one when the gain is clearly beyond the
   simulation noise.
"""
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from frp.kicktipp import expected_points

PICKS = Path("data/private/pool_picks.csv")
PAIRS = Path("data/private/pool_pairs.json")
# Matches the pool counts over the whole season, per competition (to know how many are left).
# Champions League: 8 league-phase rounds of 18 + 45 knockout matches; Copa: round of 32 (16) + 17 more;
# Premier League: only the Boxing Day round.
SEASON_MATCHES = {"LaLiga": 380, "Champions": 189, "Copa": 33, "Premier": 10}
LALIGA_CODES = {
    "ALA": "Alavés", "ATH": "Athletic Club", "ATM": "Atlético de Madrid", "FCB": "Barcelona", "BET": "Betis",
    "CEV": "Celta", "RCD": "Deportivo de La Coruña", "ELC": "Elche", "ESP": "Espanyol", "GET": "Getafe",
    "LEV": "Levante", "MGA": "Málaga", "OSA": "Osasuna", "RAC": "Racing de Santander", "RAY": "Rayo Vallecano",
    "RMA": "Real Madrid", "RSO": "Real Sociedad", "SEV": "Sevilla", "VAL": "Valencia", "VIL": "Villarreal",
}
NEIGHBOURS = 20
CANDIDATES = 6
SIMS = 20000
MIN_GAIN_SE = 2.0  # a pick only changes when its gain in P(win) is more than this many standard errors


def points_vec(ph: int, pa: int, rh: np.ndarray, ra: np.ndarray) -> np.ndarray:
    """frp.kicktipp.points for one pick against many results (arrays)."""
    sp, sr = np.sign(ph - pa), np.sign(rh - ra)
    out = np.where(sp != sr, 0, np.where(sr == 0, 3, np.where((rh - ra) == (ph - pa), 3, 2)))
    return np.where((rh == ph) & (ra == pa), 6, out)


def load_picks(path: Path = PICKS) -> pd.DataFrame:
    return pd.read_csv(path)


def load_pairs(path: Path = PAIRS) -> dict:
    """{"us": [p1, p2], "rivals": {"label": [p1, p2], ...}}"""
    return json.loads(Path(path).read_text())


def standings(picks: pd.DataFrame) -> dict[str, int]:
    return {k: int(v) for k, v in picks.groupby("player")["points"].sum().items()}


def remaining_matches(picks: pd.DataFrame, after: int = 0) -> int:
    played = picks.drop_duplicates(["competition", "round", "home"]).groupby("competition").size()
    return max(sum(SEASON_MATCHES.values()) - int(played.sum()) - after, 0)


def match_points(picks: pd.DataFrame, players: list[str]) -> np.ndarray:
    """Matches × players matrix of points (a missing pick is 0)."""
    t = picks.pivot_table(index=["competition", "round", "home"], columns="player", values="points", aggfunc="sum")
    return t.reindex(columns=players).fillna(0).to_numpy(dtype=float)


@dataclass
class RivalPicks:
    """Past LaLiga matches with their market 1X2 and every rival's pick there."""
    probs: np.ndarray        # n × 2 (P home win, P away win)
    picks: np.ndarray        # n × rivals × 2 (−1 when missing)
    rivals: list[str]

    def sample(self, p1x2, n: int, rng) -> np.ndarray:
        """n draws × rivals × 2: the rivals' picks in past matches with the closest odds."""
        dist = np.hypot(self.probs[:, 0] - p1x2[0], self.probs[:, 1] - p1x2[2])
        near = np.argsort(dist)[:NEIGHBOURS]
        return self.picks[rng.choice(near, size=n)]


def rival_model(picks: pd.DataFrame, laliga: pd.DataFrame, rivals: list[str]) -> RivalPicks:
    """`laliga`: co.uk matches (home, away, odds_1, odds_x, odds_2) with the site's team names."""
    from frp.model.market import implied_probs
    odds = {(r.home, r.away): implied_probs(r.odds_1, r.odds_x, r.odds_2) for r in laliga.itertuples()}
    rows = picks[picks["competition"] == "LaLiga"]
    probs, out = [], []
    for (_, _, home, away), g in rows.groupby(["competition", "round", "home", "away"]):
        p = odds.get((LALIGA_CODES.get(home), LALIGA_CODES.get(away)))
        if p is None:
            continue
        by = dict(zip(g["player"], g["pick"]))
        out.append([[int(x) for x in by[r].split("-")] if isinstance(by.get(r), str) else [-1, -1] for r in rivals])
        probs.append([p[0], p[2]])
    return RivalPicks(np.array(probs), np.array(out), rivals)


@dataclass
class Match:
    label: str
    matrix: np.ndarray       # 11 × 11 score probabilities
    p1x2: tuple
    weight: int = 1          # 2 for the round's double-points match


@dataclass
class Plan:
    p_win_now: dict[str, float]        # with the expected-points picks for both of us
    p_win_best: dict[str, float]       # with the recommended picks
    picks: list[tuple[str, tuple, tuple, tuple, float, float]]  # label, EP pick, ours (player 1), ours (player 2), EP cost 1, cost 2
    remaining: int


def _candidates(m: np.ndarray) -> list[tuple[int, int]]:
    scores = [(i, j) for i in range(6) for j in range(6)]
    ep = {s: expected_points(s, m) for s in scores}
    return sorted(scores, key=lambda s: -ep[s])[:CANDIDATES], ep


def plan(matches: list[Match], picks: pd.DataFrame, pairs: dict, rivals_model: RivalPicks,
         sims: int = SIMS, seed: int = 0, equal_skill: bool = True) -> Plan:
    """With `equal_skill` the rest of the season gives every player the same average points per match (the
    differences so far, 1.71–1.82, are within noise); their spread and how they agree are kept."""
    rng = np.random.default_rng(seed)
    us = pairs["us"]
    labels = list(pairs["rivals"])
    rival_players = [p for lab in labels for p in pairs["rivals"][lab]]
    players = us + rival_players
    table = standings(picks)
    base = np.array([table.get(p, 0) for p in players], dtype=float)

    # rest of the season after this matchday: bootstrap of past matches (all players together)
    hist = match_points(picks, players)
    if equal_skill:
        hist = hist - hist.mean(axis=0) + hist.mean()
    n_rest = remaining_matches(picks, after=len(matches))
    rest = np.zeros((sims, len(players)))
    for start in range(0, n_rest, 50):  # in chunks to keep memory low
        k = min(50, n_rest - start)
        rest += hist[rng.integers(0, len(hist), size=(sims, k))].sum(axis=1)
    total = base + rest

    # this matchday: results and rivals' picks
    idx_r = [players.index(p) for p in rival_players]
    order = [rivals_model.rivals.index(p) for p in rival_players]
    cands, eps, ours_pts = [], [], []
    for m in matches:
        flat = rng.choice(m.matrix.size, size=sims, p=(m.matrix / m.matrix.sum()).ravel())
        rh, ra = np.divmod(flat, m.matrix.shape[1])
        rp = rivals_model.sample(m.p1x2, sims, rng)[:, order]
        for k, col in enumerate(idx_r):
            ph, pa = rp[:, k, 0], rp[:, k, 1]
            sp, sr = np.sign(ph - pa), np.sign(rh - ra)
            pts = np.where(sp != sr, 0, np.where(sr == 0, 3, np.where((rh - ra) == (ph - pa), 3, 2)))
            pts = np.where((rh == ph) & (ra == pa), 6, pts)
            total[:, col] += np.where(ph < 0, 0, pts) * m.weight
        c, ep = _candidates(m.matrix)
        cands.append(c)
        eps.append(ep)
        ours_pts.append({s: points_vec(*s, rh, ra) * m.weight for s in c})

    rival_pairs = np.stack([total[:, [players.index(p) for p in pairs["rivals"][lab]]].sum(axis=1) for lab in labels], axis=1)

    def p_first(ours: np.ndarray) -> np.ndarray:
        best_rival = rival_pairs.max(axis=1)
        return np.where(ours > best_rival, 1.0, np.where(ours == best_rival, 0.5, 0.0))

    base_ours = total[:, 0] + total[:, 1]
    choice = [[c[0], c[0]] for c in cands]  # start: both on the expected-points pick

    def ours_total():
        return base_ours + sum(ours_pts[k][choice[k][0]] + ours_pts[k][choice[k][1]] for k in range(len(matches)))

    for _ in range(2):  # coordinate ascent, two passes
        for k in range(len(matches)):
            for who in (0, 1):
                current = ours_total()
                cur = p_first(current)
                best, best_gain = choice[k][who], 0.0
                for s in cands[k]:
                    trial = current - ours_pts[k][choice[k][who]] + ours_pts[k][s]
                    diff = p_first(trial) - cur
                    gain, se = diff.mean(), diff.std() / np.sqrt(sims)
                    if gain > best_gain and gain > MIN_GAIN_SE * se:
                        best, best_gain = s, gain
                choice[k][who] = best
    end = ours_total()

    def per_pair(ours):
        allp = np.column_stack([ours, rival_pairs])
        top = allp.max(axis=1, keepdims=True)
        share = (allp == top) / (allp == top).sum(axis=1, keepdims=True)
        return dict(zip(["us"] + labels, share.mean(axis=0).round(4).tolist()))

    rows = [(m.label + (" (double points)" if m.weight > 1 else ""), c[0], tuple(ch[0]), tuple(ch[1]),
             round((ep[c[0]] - ep[ch[0]]) * m.weight, 3), round((ep[c[0]] - ep[ch[1]]) * m.weight, 3))
            for m, c, ep, ch in zip(matches, cands, eps, choice)]
    return Plan(per_pair(base_ours + sum(ours_pts[k][cands[k][0]] * 2 for k in range(len(matches)))),
                per_pair(end), rows, n_rest)


def matches_from_site(data: dict, competition: str, double: tuple = ()) -> list[Match]:
    """Upcoming 90' matches of a website JSON (knockouts after extra time are left out). `double`: "Home – Away"
    names, as the website writes them, of the matches worth double points."""
    from frp.model.dixon_coles import matrix
    from frp.model.market import blend
    out = []
    for p in data.get("matches", []):
        if str(p.get("scored_after", 90)) not in ("None", "90") or not p.get("lambda"):  # the website writes "90"
            continue
        prob = p["prob"]
        p1x2 = (prob["1"], prob["X"], prob["2"])
        m = blend(matrix(p["lambda"]["home"], p["lambda"]["away"], p["rho"]), p1x2, 0.0)
        name = f"{p['home']} – {p['away']}"
        out.append(Match(f"{competition}: {name}", m, p1x2, 2 if name in double else 1))
    return out


def report(pl: Plan, pairs: dict, guesses: list[dict] | None = None) -> str:
    """`guesses`: the rivals' likely picks of each match (`frp.rivals.likely`), in the order of `pl.picks`."""
    from frp.rivals import lines as rival_line
    names = {"us": " + ".join(pairs["us"]), **{k: k for k in pairs["rivals"]}}
    fmt = lambda s: f"{s[0]}-{s[1]}"  # noqa: E731
    lines = [f"Pool win probability ({pl.remaining} matches left after this round)"]
    for k in pl.p_win_now:
        lines.append(f"  {names[k]}: {pl.p_win_now[k]:.1%} with the model's picks -> {pl.p_win_best[k]:.1%} with these")
    lines.append("")
    p1, p2 = pairs["us"]
    for k, (label, ep_pick, a, b, ca, cb) in enumerate(pl.picks):
        extra = "" if a == b == ep_pick else f"  (model {fmt(ep_pick)}; cost {ca:.2f} / {cb:.2f})"
        lines.append(f"{label}: {p1} {fmt(a)}, {p2} {fmt(b)}{extra}")
        if guesses and guesses[k]:
            lines.append("  " + rival_line(guesses[k], pairs.get("aliases", {})))
    return "\n".join(lines)
