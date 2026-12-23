"""Match preview (Flashscore style) generated from our data with templates, without copying anyone else's text.

Version 1: LaLiga, with the football-data.co.uk CSVs (results, half-time goals, shots, shots on target, corners).
Version 2: Champions League and Copa (`cup_preview`), with the joint model's results (all competitions, no shots or
corners) and, for every competition, the team news from BSD (`team_news`).

Every text exists in English and Spanish: each preview carries the English texts and, under "es", the same ones in
Spanish. The website shows one or the other.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from frp.reasons import reason_text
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


LANGS = ("en", "es")

_UNITS = {
    "en": {"point": ("point", "points"), "match": ("match", "matches"), "goal": ("goal", "goals"), "win": ("win", "wins"),
           "draw": ("draw", "draws"), "defeat": ("defeat", "defeats"), "clean": ("clean sheet", "clean sheets")},
    "es": {"point": ("punto", "puntos"), "match": ("partido", "partidos"), "goal": ("gol", "goles"),
           "win": ("victoria", "victorias"), "draw": ("empate", "empates"), "defeat": ("derrota", "derrotas"),
           "clean": ("portería a cero", "porterías a cero")},
}


def _plural(n: int, unit: str, lang: str = "en") -> str:
    return f"{n} {_UNITS[lang][unit][n != 1]}"


def _num(x: float, dec: int = 1, lang: str = "en") -> str:
    text = f"{x:.{dec}f}"
    return text.replace(".", ",") if lang == "es" else text


def _ordinal(n: int, lang: str = "en") -> str:
    if lang == "es":
        return f"{n}.º"
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def csv_season(d) -> str:
    """co.uk season code ("2627") of a date (the season starts in July)."""
    a = d.year if d.month >= 7 else d.year - 1
    return f"{a % 100:02d}{(a + 1) % 100:02d}"


_TEXT = {
    "en": {
        "at_home": "at home", "away_stats": "away from home", "away": "away",
        "home_sides": "home sides", "away_sides": "away sides", "ontarget": "shots on target", "corners": "corners",
        "goals": "{team}'s matches {place} average {x} goals (league: {avg}).",
        "over25": "{team}: {k} of their {n} matches {place} had over 2.5 goals.",
        "btts": "Both teams scored in {k} of {team}'s {n} matches {place}.",
        "second_half": "In {team}'s matches {place}, {pct}% of the goals come in the second half (league: {avg}%).",
        "average": "{team} average {x} {what} per match {place} ({role}' average: {avg}).",
        "concede": "{team} concede {x} shots on target per match {place} ({role}' average: {avg}).",
        "top": "top", "in_league": " in {league}",
        "table": "{team} are {pos}{league} with {pts} from {played} ({gf} scored and {ga} conceded).",
        "last_one": "their last match", "last_n": "their last {n} matches",
        "form": "In {last} they have {w}, {d} and {l} ({form}).",
        "form_alone": "{team}: in {last} they have {w}, {d} and {l} ({form}).",
        "wins": "They have won {n} in a row{l}.", "winless": "They are {n} matches without a win{l}.",
        "unbeaten": "They are unbeaten in {n} matches{l}.",
        "met_once": "They have only met once in recent seasons: {score}.",
        "h2h_one": "In their last {n} meetings, {home} won {hw}, {away} {aw} and there was {d}. The most recent: {score}.",
        "h2h": "In their last {n} meetings, {home} won {hw}, {away} {aw} and there were {d}. The most recent: {score}.",
        "h2h_ground": " {home} won the last {n} played at their ground.",
        "host": "{home} host {away}", "host_pos": "{home} ({ph}) host {away} ({pa})",
        "favourite": "; {team} start as favourites.", "even": "; a very even match.",
        "host_phase": "{home} ({ph} in the league phase) host {away} ({pa})",
        "host_in": "{home} host {away} in {name}", "Champions": "the Champions League", "Copa": "the Copa del Rey",
        "second_leg": "Second leg: {home} host {away} after a {away} {a}-{b} {home} first leg",
        "lower": "lower division",
        "prob": "{home} win {p1}%, draw {px}%, {away} win {p2}%", "at_90": " (at 90').",
        "prob_ko": "{home} {p1}%, {away} {p2}% (extra time and penalties included).",
        "last10": "{team}, last {n} matches (all competitions): {gf} goals scored and {ga} conceded per match, {clean}.",
        "out": "out: {names}", "benched_confirmed": "usual starters not in the XI: {names}",
        "benched_predicted": "usual starters not in the predicted XI: {names}",
    },
    "es": {
        "at_home": "en casa", "away_stats": "fuera de casa", "away": "fuera",
        "home_sides": "los locales", "away_sides": "los visitantes", "ontarget": "tiros a puerta", "corners": "córners",
        "goals": "Los partidos de {team} {place} promedian {x} goles (liga: {avg}).",
        "over25": "{team}: {k} de sus {n} partidos {place} tuvieron más de 2,5 goles.",
        "btts": "Marcaron los dos equipos en {k} de los {n} partidos de {team} {place}.",
        "second_half": "En los partidos de {team} {place}, el {pct}% de los goles llega en la segunda parte "
                       "(liga: {avg}%).",
        "average": "{team} promedia {x} {what} por partido {place} (media de {role}: {avg}).",
        "concede": "{team} recibe {x} tiros a puerta por partido {place} (media de {role}: {avg}).",
        "top": "líder", "in_league": " en {league}",
        "table": "{team} es {pos}{league} con {pts} en {played} ({gf} a favor y {ga} en contra).",
        "last_one": "su último partido", "last_n": "sus últimos {n} partidos",
        "form": "En {last} suma {w}, {d} y {l} ({form}).",
        "form_alone": "{team}: en {last} suma {w}, {d} y {l} ({form}).",
        "wins": "Ha ganado {n} partidos seguidos{l}.", "winless": "Lleva {n} partidos sin ganar{l}.",
        "unbeaten": "Lleva {n} partidos sin perder{l}.",
        "met_once": "Solo se han enfrentado una vez en las últimas temporadas: {score}.",
        "h2h_one": "En sus últimos {n} enfrentamientos, {home} ganó {hw}, {away} {aw} y hubo {d}. "
                   "El más reciente: {score}.",
        "h2h": "En sus últimos {n} enfrentamientos, {home} ganó {hw}, {away} {aw} y hubo {d}. "
               "El más reciente: {score}.",
        "h2h_ground": " {home} ganó los últimos {n} jugados en su campo.",
        "host": "{home} recibe a {away}", "host_pos": "{home} ({ph}) recibe a {away} ({pa})",
        "favourite": "; {team} parte como favorito.", "even": "; un partido muy igualado.",
        "host_phase": "{home} ({ph} en la fase liga) recibe a {away} ({pa})",
        "host_in": "{home} recibe a {away} en {name}", "Champions": "la Champions League", "Copa": "la Copa del Rey",
        "second_leg": "Vuelta: {home} recibe a {away} tras el {away} {a}-{b} {home} de la ida",
        "lower": "categoría inferior",
        "prob": "Gana {home} {p1}%, empate {px}%, gana {away} {p2}%", "at_90": " (a los 90').",
        "prob_ko": "{home} {p1}%, {away} {p2}% (prórroga y penaltis incluidos).",
        "last10": "{team}, últimos {n} partidos (todas las competiciones): {gf} goles a favor y {ga} en contra por "
                  "partido, {clean}.",
        "out": "bajas: {names}", "benched_confirmed": "titulares habituales fuera del once: {names}",
        "benched_predicted": "titulares habituales fuera del once previsto: {names}",
    },
}


def _form_letters(f: str, lang: str) -> str:
    """W/D/L; in Spanish V/E/D (victoria, empate, derrota)."""
    return f.translate(str.maketrans("WDL", "VED")) if lang == "es" else f


def key_stats(df: pd.DataFrame, team: str, where: str, maximum: int = 2, lang: str = "en") -> list[str]:
    """The team's most striking stats (at home or away) against the league average in that same role
    (home sides against home sides, away sides against away sides)."""
    ps = _matches(df, team, where)
    if len(ps) < 2:
        return []
    tx = _TEXT[lang]
    num = lambda x: _num(x, lang=lang)  # noqa: E731
    place = tx["at_home"] if where == "home" else tx["away_stats"]
    own, other = ("home", "away") if where == "home" else ("away", "home")
    sample_weight = min(1.0, len(ps) / 4)  # with 2-3 matches the "unusual" stats weigh less
    total = df["home_goals"] + df["away_goals"]
    team_total = ps["home_goals"] + ps["away_goals"]
    candidates = []  # (rarity, is it a shots/corners stat?, sentence)
    mean, eq = total.mean(), team_total.mean()
    candidates.append((abs(eq - mean) / max(total.std(), 0.5), False,
                       tx["goals"].format(team=team, place=place, x=num(eq), avg=num(mean))))
    over25_league, over25 = (total > 2.5).mean(), (team_total > 2.5).mean()
    candidates.append((abs(over25 - over25_league) * 2.5, False,
                       tx["over25"].format(team=team, place=place, k=round(over25 * len(ps)), n=len(ps))))
    btts_league = ((df["home_goals"] > 0) & (df["away_goals"] > 0)).mean()
    btts = ((ps["home_goals"] > 0) & (ps["away_goals"] > 0)).mean()
    candidates.append((abs(btts - btts_league) * 2.5, False,
                       tx["btts"].format(team=team, place=place, k=round(btts * len(ps)), n=len(ps))))
    if ps[["ht_home", "ht_away"]].notna().all().all() and team_total.sum() >= 4:
        frac = (team_total.sum() - (ps["ht_home"] + ps["ht_away"]).sum()) / team_total.sum()
        valid = df[["ht_home", "ht_away"]].notna().all(axis=1)
        league_total = total[valid].sum()
        league = (league_total - (df.loc[valid, "ht_home"] + df.loc[valid, "ht_away"]).sum()) / max(league_total, 1)
        candidates.append((abs(frac - league) * 3, False,
                           tx["second_half"].format(team=team, place=place, pct=round(frac * 100),
                                                    avg=round(league * 100))))
    for col in ("ontarget", "corners"):
        values = ps[f"{col}_{own}"]
        if values.notna().all():
            league = df[f"{col}_{own}"].mean()
            candidates.append((abs(values.mean() - league) / max(league, 1) * 2.5, True,
                               tx["average"].format(team=team, place=place, x=num(values.mean()), what=tx[col],
                                                    role=tx[f"{own}_sides"], avg=num(league))))
        rivals = ps[f"{col}_{other}"]
        if col == "ontarget" and rivals.notna().all():
            league = df[f"{col}_{other}"].mean()
            candidates.append((abs(rivals.mean() - league) / max(league, 1) * 2.5, True,
                               tx["concede"].format(team=team, place=place, x=num(rivals.mean()),
                                                    role=tx[f"{other}_sides"], avg=num(league))))
    candidates.sort(key=lambda c: c[0] * sample_weight, reverse=True)
    out, volume = [], 0  # at most one shots/corners stat per team: they used to crowd out the goal ones
    for _, is_volume, sentence in candidates:
        if is_volume and volume:
            continue
        volume += is_volume
        out.append(sentence)
        if len(out) == maximum:
            break
    return out


# ------------------------------------------------------------------------------------------------ texts
def _form_text(df: pd.DataFrame, team: str, where: str, table: pd.DataFrame, league: str | None = None,
               lang: str = "en") -> str:
    tx = _TEXT[lang]
    row = table.set_index("team").loc[team] if team in set(table["team"]) else None
    parts = []
    if row is not None:
        pos = int(row["pos"])
        parts.append(tx["table"].format(
            team=team, pos=tx["top"] if pos == 1 else _ordinal(pos, lang),
            league=tx["in_league"].format(league=league) if league else "", pts=_plural(int(row["pts"]), "point", lang),
            played=_plural(int(row["played"]), "match", lang), gf=_plural(int(row["gf"]), "goal", lang),
            ga=int(row["ga"])))
    f = form(df, team)
    if f:
        parts.append(tx["form" if parts else "form_alone"].format(
            team=team, last=tx["last_one"] if len(f) == 1 else tx["last_n"].format(n=len(f)),
            w=_plural(f.count("W"), "win", lang), d=_plural(f.count("D"), "draw", lang),
            l=_plural(f.count("L"), "defeat", lang), form=_form_letters(f, lang)))
    place = tx["at_home"] if where == "home" else tx["away"]
    said = None  # "good" or "bad": a good run away and a bad one overall read as a contradiction, so only one
    for kind, tone in (("wins", "good"), ("winless", "bad"), ("unbeaten", "good")):
        for d, l in ((None, ""), (where, f" {place}")):
            n = streak(df, team, kind, d)
            if n >= 3 and said in (None, tone) and not (kind == "unbeaten" and streak(df, team, "wins", d) == n):
                parts.append(tx[kind].format(n=n, l=l))
                said = tone
                break
    return " ".join(parts)


def _h2h_text(df_all: pd.DataFrame, home: str, away: str, lang: str = "en") -> str | None:
    tx = _TEXT[lang]
    hs = h2h(df_all, home, away)
    if not hs:
        return None
    last = hs[0]
    score = f"{last['home']} {int(last['home_goals'])}-{int(last['away_goals'])} {last['away']}"
    if len(hs) == 1:
        return tx["met_once"].format(score=score)

    def wins(x, team):
        own, other = ((x["home_goals"], x["away_goals"]) if x["home"] == team
                      else (x["away_goals"], x["home_goals"]))
        return own > other
    home_wins = sum(wins(x, home) for x in hs)
    away_wins = sum(wins(x, away) for x in hs)
    draws = len(hs) - home_wins - away_wins
    text = tx["h2h_one" if draws == 1 else "h2h"].format(n=len(hs), home=home, hw=home_wins, away=away, aw=away_wins,
                                                         d=_plural(draws, "draw", lang), score=score)
    at_home = [x for x in hs if x["home"] == home]
    if len(at_home) >= 2 and all(x["home_goals"] > x["away_goals"] for x in at_home):
        text += tx["h2h_ground"].format(home=home, n=len(at_home))
    return text


def _both(build) -> dict:
    """English texts at the top level (as always) and the Spanish ones under "es"."""
    return {**build("en"), "es": build("es")}


def generate_preview(home: str, away: str, df_all: pd.DataFrame, df_season: pd.DataFrame,
                     prob_1x2: tuple[float, float, float]) -> dict:
    table = standings(df_season) if len(df_season) else pd.DataFrame(columns=["team"])
    pos = table.set_index("team")["pos"].to_dict() if len(table) else {}
    p1, px, p2 = prob_1x2

    def build(lang: str) -> dict:
        tx = _TEXT[lang]
        if home in pos and away in pos:
            headline = tx["host_pos"].format(home=home, ph=_ordinal(pos[home], lang), away=away,
                                             pa=_ordinal(pos[away], lang)) + _favourite(home, away, p1, p2, lang)
        else:
            headline = tx["host"].format(home=home, away=away) + "."
        return {
            "headline": headline,
            "form": [_form_text(df_season, home, "home", table, lang=lang),
                     _form_text(df_season, away, "away", table, lang=lang)],
            "h2h": _h2h_text(df_all, home, away, lang),
            "stats": key_stats(df_season, home, "home", lang=lang) + key_stats(df_season, away, "away", lang=lang),
            "probability": tx["prob"].format(home=home, away=away, **_percents(p1, px, p2)) + ".",
        }
    return _both(build)


def _favourite(home: str, away: str, p1: float, p2: float, lang: str) -> str:
    tx = _TEXT[lang]
    return tx["favourite"].format(team=home if p1 > p2 else away) if abs(p1 - p2) > 0.15 else tx["even"]


def _percents(p1: float, px: float, p2: float) -> dict:
    return {"p1": round(p1 * 100), "px": round(px * 100), "p2": round(p2 * 100)}


# ------------------------------------------------------------------------------- Champions League and Copa
LEAGUE_NAMES = {"LaLiga": "LaLiga", "SP2": "Segunda División", "E0": "the Premier League", "D1": "the Bundesliga",
                "I1": "Serie A", "F1": "Ligue 1", "N1": "the Eredivisie", "P1": "the Primeira Liga",
                "B1": "the Belgian Pro League", "T1": "the Süper Lig", "SC0": "the Scottish Premiership",
                "G1": "the Greek Super League"}
LEAGUE_NAMES_ES = {"LaLiga": "LaLiga", "SP2": "Segunda División", "E0": "la Premier League", "D1": "la Bundesliga",
                   "I1": "la Serie A", "F1": "la Ligue 1", "N1": "la Eredivisie", "P1": "la Primeira Liga",
                   "B1": "la Pro League belga", "T1": "la Süper Lig", "SC0": "la Premiership escocesa",
                   "G1": "la Superliga griega"}
_CUPS = {"Champions", "Copa"}


def _season_start(d):
    return d.replace(year=d.year if d.month >= 7 else d.year - 1, month=7, day=1)


def _league_of(season: pd.DataFrame, team: str) -> str | None:
    """The team's domestic league this season (the one with most matches), if we have it."""
    own = _matches(season, team)
    own = own[~own["competition"].isin(_CUPS)]
    return own["competition"].mode().iloc[0] if len(own) else None


def _last10_text(season: pd.DataFrame, team: str, lang: str = "en") -> str | None:
    ps = _matches(season, team).tail(10)
    if len(ps) < 3:
        return None
    gf = sum(f.home_goals if f.home == team else f.away_goals for f in ps.itertuples())
    ga = sum(f.away_goals if f.home == team else f.home_goals for f in ps.itertuples())
    clean = sum((f.away_goals if f.home == team else f.home_goals) == 0 for f in ps.itertuples())
    return _TEXT[lang]["last10"].format(team=team, n=len(ps), gf=_num(gf / len(ps), lang=lang),
                                        ga=_num(ga / len(ps), lang=lang), clean=_plural(clean, "clean", lang))


def cup_preview(match: dict, comp: str, df_all: pd.DataFrame, today) -> dict:
    """Preview of a Champions League or Copa match from the website JSON (`match`) and the joint model's data."""
    home, away = match["home"], match["away"]
    season = df_all[df_all["date"] >= _season_start(today)]
    ko = match.get("knockout") or {}
    leagues = {t: _league_of(season, t) for t in (home, away)}
    tables = {t: standings(season[season["competition"] == l]) if l else pd.DataFrame(columns=["team"])
              for t, l in leagues.items()}
    league_phase = comp == "Champions" and ko.get("type") in (None, "league")
    pos = {}
    if league_phase:
        rounds = season["round"] if "round" in season else pd.Series("", index=season.index)
        phase = season[(season["competition"] == "Champions") & (rounds == "league-phase")]
        pos = standings(phase).set_index("team")["pos"].to_dict() if len(phase) else {}
    p1, px, p2 = match["prob"]["1"], match["prob"]["X"], match["prob"]["2"]

    def build(lang: str) -> dict:
        tx = _TEXT[lang]
        teams = {"home": home, "away": away}
        if league_phase and home in pos and away in pos:
            headline = tx["host_phase"].format(**teams, ph=_ordinal(pos[home], lang), pa=_ordinal(pos[away], lang))
        elif not league_phase and ko.get("type") == "second_leg" and ko.get("first_leg"):
            a, b = ko["first_leg"].split("-")  # first-leg orientation: the current away side was at home
            headline = tx["second_leg"].format(**teams, a=a, b=b)
        else:
            headline = tx["host_in"].format(**teams, name=tx["Champions" if comp == "Champions" else "Copa"])
        if comp == "Copa":
            level = {t: ("LaLiga" if l == "LaLiga" else "Segunda División" if l == "SP2" else tx["lower"])
                     for t, l in leagues.items()}
            if level[home] != level[away]:
                headline += f": {', '.join(f'{t} ({level[t]})' for t in (home, away))}"
        headline += _favourite(home, away, p1, p2, lang)
        names = LEAGUE_NAMES_ES if lang == "es" else LEAGUE_NAMES
        if px > 0:
            prob = tx["prob"].format(**teams, **_percents(p1, px, p2))
            prob += tx["at_90"] if match.get("scored_after") == "90" else "."
        else:  # Champions League knockouts: the pool counts extra time and penalties
            prob = tx["prob_ko"].format(**teams, **_percents(p1, px, p2))
        return {"headline": headline,
                "form": [_form_text(season, t, where, tables[t], names.get(leagues[t]), lang)
                         for t, where in ((home, "home"), (away, "away"))],
                "h2h": _h2h_text(df_all, home, away, lang),
                "stats": [x for x in (_last10_text(season, home, lang), _last10_text(season, away, lang)) if x],
                "probability": prob}
    return _both(build)


# ----------------------------------------------------------------------------------- team news (BSD)
def team_news(match: dict, lang: str = "en") -> list[str]:
    """One sentence per team with its absences and the usual starters out of the XI (from the lineup summary)."""
    tx = _TEXT[lang]
    lineup = match.get("lineup") or {}
    if lineup.get("status") not in ("predicted", "confirmed"):
        return []
    out = []
    for side in ("home", "away"):
        b = lineup.get(side) or {}
        team = match[side]
        absences = [f"{a['name']} ({reason_text(a['reason'], lang)})" for a in b.get("absences") or []]
        names = {a["name"] for a in b.get("absences") or []}
        benched = [n for n in (b.get("missing") or {}).get("attack", []) + (b.get("missing") or {}).get("defence", [])
                   if n not in names]
        parts = []
        if absences:
            parts.append(tx["out"].format(names=", ".join(absences)))
        if benched:
            parts.append(tx[f"benched_{lineup['status']}"].format(names=", ".join(benched)))
        if parts:
            out.append(f"{team}: {'; '.join(parts)}.")
    return out


def add_news(match: dict) -> None:
    """Puts the team news inside the match's preview, in both languages (and creates the preview if there's none)."""
    if not team_news(match):
        return
    if match.get("preview") is None:
        empty = {"headline": f"{match['home']} – {match['away']}", "form": [], "h2h": None, "stats": [],
                 "probability": ""}
        match["preview"] = {**empty, "es": dict(empty)}
    match["preview"]["news"] = team_news(match)
    match["preview"].setdefault("es", {})["news"] = team_news(match, "es")
