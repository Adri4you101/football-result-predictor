"""Match preview (Flashscore style) generated from our data with templates, without copying anyone else's text.

Version 1: LaLiga, with the football-data.co.uk CSVs (results, half-time goals, shots, shots on target, corners).
Version 2: Champions League and Copa (`cup_preview`), with the joint model's results (all competitions, no shots or
corners) and, for every competition, the team news from BSD (`team_news`).
"""
from pathlib import Path

import numpy as np
import pandas as pd

from frp.sources.couk import _date, read_couk_csv
from frp.teams import normalize

_COLUMNS = {"FTHG": "home_goals", "FTAG": "away_goals", "HTHG": "ht_home", "HTAG": "ht_away",
            "HS": "shots_home", "AS": "shots_away", "HST": "ontarget_home", "AST": "ontarget_away",
            "HC": "corners_home", "AC": "corners_away"}


def load_stats(paths: list[Path]) -> pd.DataFrame:
    parts = []
    for path in paths:
        df = read_couk_csv(Path(path).read_bytes()).dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])
        if df.empty:
            continue
        p = pd.DataFrame({"date": df["Date"].map(_date), "season": Path(path).stem.split("_")[-1],
                          "home": df["HomeTeam"].map(normalize), "away": df["AwayTeam"].map(normalize)})
        for orig, dest in _COLUMNS.items():
            p[dest] = pd.to_numeric(df[orig], errors="coerce") if orig in df else np.nan
        parts.append(p)
    return pd.concat(parts, ignore_index=True).sort_values("date", kind="stable").reset_index(drop=True)


# ----------------------------------------------------------------------------------------------- calculations
def _matches(df: pd.DataFrame, team: str, where: str | None = None) -> pd.DataFrame:
    home, away = df["home"] == team, df["away"] == team
    mask = home if where == "home" else away if where == "away" else (home | away)
    return df[mask].sort_values("date", kind="stable")


def _result(f, team: str) -> str:
    own, other = ((f.home_goals, f.away_goals) if f.home == team else (f.away_goals, f.home_goals))
    return "W" if own > other else "D" if own == other else "L"


def form(df: pd.DataFrame, team: str, n: int = 5) -> str:
    return "".join(_result(f, team) for f in _matches(df, team).tail(n).itertuples())


def streak(df: pd.DataFrame, team: str, kind: str, where: str | None = None) -> int:
    """Consecutive (most recent) matches of `kind`: "wins", "winless" or "unbeaten"."""
    ok = {"wins": {"W"}, "winless": {"D", "L"}, "unbeaten": {"W", "D"}}[kind]
    n = 0
    for f in reversed(list(_matches(df, team, where).itertuples())):
        if _result(f, team) not in ok:
            break
        n += 1
    return n


def standings(df: pd.DataFrame) -> pd.DataFrame:
    rows = {}
    for f in df.itertuples():
        for team, gf, ga in ((f.home, f.home_goals, f.away_goals), (f.away, f.away_goals, f.home_goals)):
            e = rows.setdefault(team, {"team": team, "played": 0, "pts": 0, "gf": 0, "ga": 0})
            e["played"] += 1
            e["gf"] += gf
            e["ga"] += ga
            e["pts"] += 3 if gf > ga else 1 if gf == ga else 0
    t = pd.DataFrame(rows.values())
    t["gd"] = t["gf"] - t["ga"]
    t["h2h_pts"], t["h2h_gd"] = 0, 0
    for _, tied in t.groupby("pts"):  # LaLiga: teams level on points go by their head-to-head, once complete
        if len(tied) > 1 and _h2h_complete(df, list(tied["team"])):
            mini = standings_basic(df[df["home"].isin(tied["team"]) & df["away"].isin(tied["team"])])
            t.loc[tied.index, "h2h_pts"] = tied["team"].map(mini.set_index("team")["pts"]).values
            t.loc[tied.index, "h2h_gd"] = tied["team"].map(mini.set_index("team")["gd"]).values
    t = t.sort_values(["pts", "h2h_pts", "h2h_gd", "gd", "gf"], ascending=False, kind="stable").reset_index(drop=True)
    t["pos"] = t.index + 1
    return t


def _h2h_complete(df: pd.DataFrame, teams: list[str]) -> bool:
    """Every tied team has played every other one home and away."""
    played = set(zip(df["home"], df["away"]))
    return all((a, b) in played for a in teams for b in teams if a != b)


def standings_basic(df: pd.DataFrame) -> pd.DataFrame:
    rows = {}
    for f in df.itertuples():
        for team, gf, ga in ((f.home, f.home_goals, f.away_goals), (f.away, f.away_goals, f.home_goals)):
            e = rows.setdefault(team, {"team": team, "pts": 0, "gd": 0})
            e["gd"] += gf - ga
            e["pts"] += 3 if gf > ga else 1 if gf == ga else 0
    return pd.DataFrame(rows.values(), columns=["team", "pts", "gd"])


def h2h(df: pd.DataFrame, a: str, b: str, n: int = 5) -> list[dict]:
    m = df[((df["home"] == a) & (df["away"] == b)) | ((df["home"] == b) & (df["away"] == a))]
    return m.sort_values("date", ascending=False, kind="stable").head(n).to_dict("records")


def _plural(n: int, singular: str, plural: str | None = None) -> str:
    return f"{n} {singular if n == 1 else (plural or singular + 's')}"


def _num(x: float, dec: int = 1) -> str:
    return f"{x:.{dec}f}"


def _ordinal(n: int) -> str:
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def csv_season(d) -> str:
    """co.uk season code ("2627") of a date (the season starts in July)."""
    a = d.year if d.month >= 7 else d.year - 1
    return f"{a % 100:02d}{(a + 1) % 100:02d}"


def key_stats(df: pd.DataFrame, team: str, where: str, maximum: int = 2) -> list[str]:
    """The team's most striking stats (at home or away) against the league average in that same role
    (home sides against home sides, away sides against away sides)."""
    ps = _matches(df, team, where)
    if len(ps) < 2:
        return []
    place = "at home" if where == "home" else "away from home"
    own = "home" if where == "home" else "away"
    other = "away" if where == "home" else "home"
    role = "home sides" if where == "home" else "away sides"
    opponents = "away sides" if where == "home" else "home sides"
    sample_weight = min(1.0, len(ps) / 4)  # with 2-3 matches the "unusual" stats weigh less
    total = df["home_goals"] + df["away_goals"]
    team_total = ps["home_goals"] + ps["away_goals"]
    candidates = []  # (rarity, sentence)
    mean, eq = total.mean(), team_total.mean()
    candidates.append((abs(eq - mean) / max(total.std(), 0.5),
                       f"{team}'s matches {place} average {_num(eq)} goals (league: {_num(mean)})."))
    over25_league, over25 = (total > 2.5).mean(), (team_total > 2.5).mean()
    candidates.append((abs(over25 - over25_league) * 2.5,
                       f"{team}: {round(over25 * len(ps))} of their {len(ps)} matches {place} had over 2.5 goals."))
    btts_league = ((df["home_goals"] > 0) & (df["away_goals"] > 0)).mean()
    btts = ((ps["home_goals"] > 0) & (ps["away_goals"] > 0)).mean()
    candidates.append((abs(btts - btts_league) * 2.5,
                       f"Both teams scored in {round(btts * len(ps))} of {team}'s {len(ps)} matches {place}."))
    if ps[["ht_home", "ht_away"]].notna().all().all() and team_total.sum() >= 4:
        frac = (team_total.sum() - (ps["ht_home"] + ps["ht_away"]).sum()) / team_total.sum()
        valid = df[["ht_home", "ht_away"]].notna().all(axis=1)
        league_total = total[valid].sum()
        league = (league_total - (df.loc[valid, "ht_home"] + df.loc[valid, "ht_away"]).sum()) / max(league_total, 1)
        candidates.append((abs(frac - league) * 3,
                           f"In {team}'s matches {place}, {round(frac * 100)}% of the goals come in the "
                           f"second half (league: {round(league * 100)}%)."))
    for col, text in (("ontarget", "shots on target"), ("corners", "corners")):
        values = ps[f"{col}_{own}"]
        if values.notna().all():
            league = df[f"{col}_{own}"].mean()
            candidates.append((abs(values.mean() - league) / max(league, 1) * 2.5,
                               f"{team} average {_num(values.mean())} {text} per match {place} "
                               f"({role}' average: {_num(league)})."))
        rivals = ps[f"{col}_{other}"]
        if col == "ontarget" and rivals.notna().all():
            league = df[f"{col}_{other}"].mean()
            candidates.append((abs(rivals.mean() - league) / max(league, 1) * 2.5,
                               f"{team} concede {_num(rivals.mean())} shots on target per match {place} "
                               f"({opponents}' average: {_num(league)})."))
    candidates.sort(key=lambda c: c[0] * sample_weight, reverse=True)
    out, volume = [], 0  # at most one shots/corners stat per team: they used to crowd out the goal ones
    for _, sentence in candidates:
        is_volume = "shots on target" in sentence or "corners" in sentence
        if is_volume and volume:
            continue
        volume += is_volume
        out.append(sentence)
        if len(out) == maximum:
            break
    return out


# ------------------------------------------------------------------------------------------------ texts
def _form_text(df: pd.DataFrame, team: str, where: str, table: pd.DataFrame, league: str | None = None) -> str:
    row = table.set_index("team").loc[team] if team in set(table["team"]) else None
    parts = []
    if row is not None:
        pos = int(row["pos"])
        where_in = f" in {league}" if league else ""
        parts.append(f"{team} are {'top' if pos == 1 else _ordinal(pos)}{where_in} with {_plural(int(row['pts']), 'point')} from "
                     f"{_plural(int(row['played']), 'match', 'matches')} ({_plural(int(row['gf']), 'goal')} scored and "
                     f"{int(row['ga'])} conceded).")
    f = form(df, team)
    if f:
        w, d, l = f.count("W"), f.count("D"), f.count("L")
        last = "their last match" if len(f) == 1 else f"their last {len(f)} matches"
        parts.append(f"{'In' if parts else team + ': in'} {last} they have {_plural(w, 'win')}, {_plural(d, 'draw')} and "
                     f"{_plural(l, 'defeat')} ({f}).")
    place = "at home" if where == "home" else "away"
    said = None  # "good" or "bad": a good run away and a bad one overall read as a contradiction, so only one
    for kind, template, tone in (("wins", "They have won {n} in a row{l}.", "good"),
                                 ("winless", "They are {n} matches without a win{l}.", "bad"),
                                 ("unbeaten", "They are unbeaten in {n} matches{l}.", "good")):
        for d, l in ((None, ""), (where, f" {place}")):
            n = streak(df, team, kind, d)
            if n >= 3 and said in (None, tone) and not (kind == "unbeaten" and streak(df, team, "wins", d) == n):
                parts.append(template.format(n=n, l=l))
                said = tone
                break
    return " ".join(parts)


def _h2h_text(df_all: pd.DataFrame, home: str, away: str) -> str | None:
    hs = h2h(df_all, home, away)
    if not hs:
        return None
    last = hs[0]
    score = f"{last['home']} {int(last['home_goals'])}-{int(last['away_goals'])} {last['away']}"
    if len(hs) == 1:
        return f"They have only met once in recent seasons: {score}."

    def wins(x, team):
        own, other = ((x["home_goals"], x["away_goals"]) if x["home"] == team
                      else (x["away_goals"], x["home_goals"]))
        return own > other
    home_wins = sum(wins(x, home) for x in hs)
    away_wins = sum(wins(x, away) for x in hs)
    text = (f"In their last {len(hs)} meetings, {home} won {home_wins}, {away} {away_wins} and there "
            f"{'was' if len(hs) - home_wins - away_wins == 1 else 'were'} "
            f"{_plural(len(hs) - home_wins - away_wins, 'draw')}. The most recent: {score}.")
    at_home = [x for x in hs if x["home"] == home]
    if len(at_home) >= 2 and all(x["home_goals"] > x["away_goals"] for x in at_home):
        text += f" {home} won the last {len(at_home)} played at their ground."
    return text


def generate_preview(home: str, away: str, df_all: pd.DataFrame, df_season: pd.DataFrame,
                     prob_1x2: tuple[float, float, float]) -> dict:
    table = standings(df_season) if len(df_season) else pd.DataFrame(columns=["team"])
    pos = table.set_index("team")["pos"].to_dict() if len(table) else {}
    if home in pos and away in pos:
        headline = f"{home} ({_ordinal(pos[home])}) host {away} ({_ordinal(pos[away])})"
        favourite = home if prob_1x2[0] > prob_1x2[2] else away
        headline += f"; {favourite} start as favourites." if abs(prob_1x2[0] - prob_1x2[2]) > 0.15 else \
            "; a very even match."
    else:
        headline = f"{home} host {away}."
    p1, px, p2 = prob_1x2
    return {
        "headline": headline,
        "form": [_form_text(df_season, home, "home", table), _form_text(df_season, away, "away", table)],
        "h2h": _h2h_text(df_all, home, away),
        "stats": key_stats(df_season, home, "home") + key_stats(df_season, away, "away"),
        "probability": f"{home} win {round(p1 * 100)}%, draw {round(px * 100)}%, "
                       f"{away} win {round(p2 * 100)}%.",
    }


# ------------------------------------------------------------------------------- Champions League and Copa
LEAGUE_NAMES = {"LaLiga": "LaLiga", "SP2": "Segunda División", "E0": "the Premier League", "D1": "the Bundesliga",
                "I1": "Serie A", "F1": "Ligue 1", "N1": "the Eredivisie", "P1": "the Primeira Liga",
                "B1": "the Belgian Pro League", "T1": "the Süper Lig", "SC0": "the Scottish Premiership",
                "G1": "the Greek Super League"}
_CUPS = {"Champions", "Copa"}


def _season_start(d):
    return d.replace(year=d.year if d.month >= 7 else d.year - 1, month=7, day=1)


def _league_of(season: pd.DataFrame, team: str) -> str | None:
    """The team's domestic league this season (the one with most matches), if we have it."""
    own = _matches(season, team)
    own = own[~own["competition"].isin(_CUPS)]
    return own["competition"].mode().iloc[0] if len(own) else None


def _last10_text(season: pd.DataFrame, team: str) -> str | None:
    ps = _matches(season, team).tail(10)
    if len(ps) < 3:
        return None
    gf = sum(f.home_goals if f.home == team else f.away_goals for f in ps.itertuples())
    ga = sum(f.away_goals if f.home == team else f.home_goals for f in ps.itertuples())
    clean = sum((f.away_goals if f.home == team else f.home_goals) == 0 for f in ps.itertuples())
    return (f"{team}, last {len(ps)} matches (all competitions): {_num(gf / len(ps))} goals scored and "
            f"{_num(ga / len(ps))} conceded per match, {_plural(clean, 'clean sheet')}.")


def cup_preview(match: dict, comp: str, df_all: pd.DataFrame, today) -> dict:
    """Preview of a Champions League or Copa match from the website JSON (`match`) and the joint model's data."""
    home, away = match["home"], match["away"]
    season = df_all[df_all["date"] >= _season_start(today)]
    ko = match.get("knockout") or {}
    leagues = {t: _league_of(season, t) for t in (home, away)}
    if comp == "Champions" and ko.get("type") in (None, "league"):
        rounds = season["round"] if "round" in season else pd.Series("", index=season.index)
        phase = season[(season["competition"] == "Champions") & (rounds == "league-phase")]
        pos = standings(phase).set_index("team")["pos"].to_dict() if len(phase) else {}
        if home in pos and away in pos:
            headline = (f"{home} ({_ordinal(pos[home])} in the league phase) host {away} "
                        f"({_ordinal(pos[away])})")
        else:
            headline = f"{home} host {away} in the Champions League"
    elif ko.get("type") == "second_leg" and ko.get("first_leg"):
        a, b = ko["first_leg"].split("-")  # first-leg orientation: the current away side was at home
        headline = f"Second leg: {home} host {away} after a {away} {a}-{b} {home} first leg"
    else:
        name = "the Champions League" if comp == "Champions" else "the Copa del Rey"
        headline = f"{home} host {away} in {name}"
    if comp == "Copa":
        level = {t: ("LaLiga" if l == "LaLiga" else "Segunda" if l == "SP2" else "lower") for t, l in leagues.items()}
        if level[home] != level[away]:
            headline += f": {', '.join(f'{t} ({_level_text(level[t])})' for t in (home, away))}"
    p1, px, p2 = match["prob"]["1"], match["prob"]["X"], match["prob"]["2"]
    favourite = home if p1 > p2 else away
    headline += f"; {favourite} start as favourites." if abs(p1 - p2) > 0.15 else "; a very even match."

    def form_for(team, where):
        league = leagues[team]
        table = standings(season[season["competition"] == league]) if league else pd.DataFrame(columns=["team"])
        return _form_text(season, team, where, table, LEAGUE_NAMES.get(league))
    if px > 0:
        prob = f"{home} win {round(p1 * 100)}%, draw {round(px * 100)}%, {away} win {round(p2 * 100)}%"
        prob += " (at 90')." if match.get("scored_after") == "90" else "."
    else:  # Champions League knockouts: the pool counts extra time and penalties
        prob = f"{home} {round(p1 * 100)}%, {away} {round(p2 * 100)}% (extra time and penalties included)."
    return {"headline": headline,
            "form": [form_for(home, "home"), form_for(away, "away")],
            "h2h": _h2h_text(df_all, home, away),
            "stats": [t for t in (_last10_text(season, home), _last10_text(season, away)) if t],
            "probability": prob}


def _level_text(level: str) -> str:
    return {"LaLiga": "LaLiga", "Segunda": "Segunda División", "lower": "lower division"}[level]


# ----------------------------------------------------------------------------------- team news (BSD)
def _reason(r: str) -> str:
    """"injury (Muscle Injury)" → "muscle injury"; "suspension (…)" → "suspended"; the rest as it is."""
    if r.startswith("injury (") and r.endswith(")"):
        return r[8:-1].lower()
    return "suspended" if r.startswith("suspension") or r == "red card suspension" else r


def team_news(match: dict) -> list[str]:
    """One sentence per team with its absences and the usual starters out of the XI (from the lineup summary)."""
    lineup = match.get("lineup") or {}
    if lineup.get("status") not in ("predicted", "confirmed"):
        return []
    out = []
    for side in ("home", "away"):
        b = lineup.get(side) or {}
        team = match[side]
        absences = [f"{a['name']} ({_reason(a['reason'])})" for a in b.get("absences") or []]
        names = {a["name"] for a in b.get("absences") or []}
        benched = [n for n in (b.get("missing") or {}).get("attack", []) + (b.get("missing") or {}).get("defence", [])
                   if n not in names]
        parts = []
        if absences:
            parts.append(f"out: {', '.join(absences)}")
        if benched:
            verb = "not in the XI" if lineup["status"] == "confirmed" else "not in the predicted XI"
            parts.append(f"usual starters {verb}: {', '.join(benched)}")
        if parts:
            out.append(f"{team}: {'; '.join(parts)}.")
    return out
