import argparse
import json
from datetime import date, datetime, timezone
from pathlib import Path

RAW = Path("data/raw")
CONFIG = Path("data/config.json")
EVALUATION = Path("docs/EVALUATION.md")
OUTPUT = Path("site/data/laliga.json")
ESPN = RAW / "espn"
ESPN_START = {"Champions": date(2023, 7, 1), "Copa": date(2023, 10, 1)}
KICKTIPP_ROUNDS = {"Champions": None, "Copa": {"round-of-32", "round-of-16", "quarterfinals", "semifinals", "final"}}
ESPN_BACKTEST_START = date(2024, 7, 1)
BACKTEST_START = date(2025, 7, 1)  # 2025/26 season: the weight is chosen
EVALUATION_CUTOFF = date(2026, 7, 1)  # 2026/27 season: measured, without having chosen anything with it


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="frp", description="Football pool predictor")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("update", help="Downloads history, fixtures and odds")
    sub.add_parser("predict", help="Generates site/data/laliga.json")
    sub.add_parser("backtest", help="Evaluates the model and chooses the model/market weight")
    sub.add_parser("alert", help="If the confirmed XI of a match in the next hour is out, recomputes and alerts")
    c = sub.add_parser("compare", help="Your logged picks vs the model's (phase 5)")
    c.add_argument("--telegram", action="store_true", help="send the summary to Telegram instead of printing it")
    d = sub.add_parser("drift", help="Weekly drift alarm: corrects a repeated, proven LaLiga bias")
    d.add_argument("--telegram", action="store_true", help="send the report to Telegram when a factor changes")
    q = sub.add_parser("pool", help="Probability of winning the pairs pool and the pair's picks (private data)")
    q.add_argument("--matches", help="JSON like site/data/*.json with the round to play (default: the website's)")
    q.add_argument("--within-hours", type=float, default=48, help="only matches starting within this many hours")
    q.add_argument("--telegram", action="store_true", help="send it to Telegram instead of printing it")
    return p


def history():
    from frp.sources.couk import load_matches
    return load_matches(sorted(RAW.glob("SP1_*.csv")))


def read_config() -> dict:
    from frp.config import model_config
    return model_config(CONFIG)["LaLiga"]


EUROPE = RAW / "europe"
RFEF = RAW / "rfef"
BSD = RAW / "bsd"
BSD_COMPS = ("LaLiga", "Champions", "Copa")


def bsd_client():
    from frp.config import secret
    from frp.sources.bsd import BsdClient
    token = secret("BZZOIRO_API_KEY")
    return BsdClient(token) if token else None


def bsd_records() -> list:
    """Saved confirmed lineups (all competitions together: a Spanish team's usual XI counts LaLiga and the
    Champions League)."""
    import json

    from frp.lineups import records
    events, lineups = [], {}
    for comp in BSD_COMPS:
        path = BSD / f"events_{comp}.json"
        if path.exists():
            events += json.loads(path.read_text())
        for f in (BSD / "lineups" / comp).glob("*.json"):
            lineups[int(f.stem)] = json.loads(f.read_text())
    return records(events, lineups)


def _update_bsd(client, today) -> None:
    """Saves the confirmed lineups of recently finished matches (for the usual XI)."""
    import json
    from datetime import timedelta
    for comp in BSD_COMPS:
        path = BSD / f"events_{comp}.json"
        previous = {e["id"]: e for e in json.loads(path.read_text())} if path.exists() else {}
        # first time (empty cache): the whole season, to have the usual XI; afterwards, the last 2 weeks
        since = today - timedelta(days=14) if path.exists() else date(today.year if today.month >= 7 else today.year - 1, 7, 1)
        for e in client.events(comp, since, today, status="finished"):
            previous[e["id"]] = e
            client.lineup(e["id"], cache=BSD / "lineups" / comp)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(sorted(previous.values(), key=lambda e: e["event_date"]), ensure_ascii=False))


def rfef_season(d: date) -> str:
    return f"{d.year}-{d.year + 1}" if d.month >= 7 else f"{d.year - 1}-{d.year}"


def rfef_data():
    """Primera RFEF group 1, without a competition column (its own model, only that league)."""
    from frp.sources.rfef import load_rfef, to_dataframe
    matches = load_rfef(RFEF)
    return matches, to_dataframe(matches).drop(columns=["competition"], errors="ignore")


SEGUNDA_COMPETITIONS = {"Copa"}  # measured: improves the Copa, adds nothing to the Champions League


def training(include_europe: bool = True, segunda: bool = False):
    """LaLiga (co.uk) + Champions and Copa (ESPN, results at 90') + foreign leagues (co.uk), to rate
    European opponents better; with `segunda`, also the Segunda División, to rate Copa opponents better."""
    import pandas as pd

    from frp.sources.espn import load, to_dataframe
    from frp.sources.europe import load_europe
    league = history().assign(competition="LaLiga", neutral=False)
    espn = [to_dataframe(load(ESPN / c)) for c in ESPN_START if (ESPN / c).exists()]
    paths = [f for f in sorted(EUROPE.glob("*.csv")) if segunda or not f.name.startswith("SP2_")] \
        if include_europe and EUROPE.exists() else []
    europe = [load_europe(paths)] if paths else []
    return pd.concat([league, *[e for e in espn + europe if len(e)]], ignore_index=True)


def training_for(comp: str):
    return training(segunda=comp in SEGUNDA_COMPETITIONS)


def cmd_update() -> int:
    from frp.sources.couk import download_seasons
    from frp.sources.fdorg import download_fixtures
    import httpx

    from frp.sources.espn import download_range
    from frp.sources.europe import download_europe
    paths = download_seasons(dest=RAW)
    download_fixtures(RAW / "fixtures.csv")
    print(f"Downloaded {len(paths)} seasons and fixtures.csv")
    europe_failures = rfef_failures = 0
    try:  # bar pool: if it fails, the rest carries on
        from frp.sources.rfef import download_rfef
        with httpx.Client(timeout=30) as c:
            current = rfef_season(datetime.now(timezone.utc).date())
            download_rfef(current, RFEF, c, rounds=range(1, 39), pause=4)
        print("Primera RFEF: up to date")
    except Exception as e:
        rfef_failures = 1
        print(f"Primera RFEF: ERROR {type(e).__name__}: {e}")
    bsd_failures = 0
    bsd = bsd_client()
    if bsd:
        try:  # lineups (phase 3): if it fails, the rest carries on
            _update_bsd(bsd, datetime.now(timezone.utc).date())
            print("BSD (lineups): up to date")
        except Exception as e:
            bsd_failures = 1
            print(f"BSD (lineups): ERROR {type(e).__name__}: {e}")
        finally:
            bsd.close()
    failed = download_europe(EUROPE)  # not essential: the model carries on with whatever is cached
    europe_failures = 1 if failed else 0
    print("European leagues: up to date" if not failed else f"European leagues: failed {', '.join(failed)}")
    today = datetime.now(timezone.utc).date()
    from datetime import timedelta
    failures = 0
    with httpx.Client(timeout=30) as client:
        for comp, start in ESPN_START.items():
            try:  # ESPN is unofficial: if it fails, LaLiga carries on
                download_range(comp, start, today + timedelta(days=10), ESPN, client)
                print(f"ESPN {comp}: up to date")
            except Exception as e:
                failures += 1
                print(f"ESPN {comp}: ERROR {type(e).__name__}: {e}")
    return 1 if (failures or europe_failures or rfef_failures or bsd_failures) else 0


def _row(name: str, r) -> str:
    return f"| {name} | {r.hit_1x2:.1%} | {r.hit_exact:.1%} | {r.mean_points:.2f} | {r.log_loss:.3f} |"


def _trial_section(selection, test, weight: float) -> list[str]:
    """Production since 2026-12-22 ("1X2 odds + over/under 2.5") against the previous model, matches with goal odds."""
    from frp.evaluation import evaluate_trial
    lines = [
        "## Current model (1X2 + over/under 2.5) against the previous one (Dixon-Coles blend)",
        "",
        "Same matches (those with goal odds). Since 2026-12-22 production uses the 1X2 + over/under 2.5 model "
        "whenever there are goal odds: better exact-score likelihood in every season over 9,387 matches of 12 "
        "leagues (`docs/research/ASIAN_HANDICAP.md`). With ~150 matches, ±0.1 pts/match is noise.",
        "",
        "| Season | Matches | Current (pts/match) | Previous (pts/match) | Difference |",
        "|---|---|---|---|---|",
    ]
    for name, preds in (("2025/26", selection), ("2026/27", test)):
        trial, production = evaluate_trial(preds, weight)
        if trial.n:
            diff = trial.mean_points - production.mean_points
            lines.append(f"| {name} | {trial.n} | {trial.mean_points:.2f} | {production.mean_points:.2f} | {diff:+.2f} |")
    return lines + [""]


def rfef_accuracy(xi: float) -> dict | None:
    """1X2 accuracy of the Primera RFEF model with temporal validation, against "the home side always wins"."""
    import numpy as np

    from frp.evaluation import predictions
    from frp.model.market import prob_1x2
    if not RFEF.exists():
        return None
    _, df = rfef_data()
    if len(df) < 100:
        return None
    today = datetime.now(timezone.utc).date()
    since = date(int(rfef_season(today)[:4]), 7, 1)  # only the current season is measured (what the website says)
    preds = predictions(df, since=since, xi=xi)
    if len(preds) < 30:
        return None
    from frp.bar import bet_rfef
    sign = lambda m: 0 if m[0] > m[1] else 1 if m[0] == m[1] else 2  # noqa: E731
    actuals = [sign(p.actual) for p in preds]
    probs = [prob_1x2(p.matrix) for p in preds]
    rule = ["1X2".index(bet_rfef(pr)[0]) for pr in probs]
    counts, frequent = [0, 0, 0], []  # the most frequent outcome to date in the season (walk-forward)
    for r in actuals:
        frequent.append(int(np.argmax(counts)))
        counts[r] += 1
    rate = lambda picks: round(float(np.mean([a == b for a, b in zip(picks, actuals)])), 4)  # noqa: E731
    return {"since": since.isoformat(), "n": len(preds), "model": rate(rule),
            "model_argmax": rate([int(np.argmax(pr)) for pr in probs]),
            "always_home": rate([0] * len(actuals)), "most_frequent": rate(frequent)}


def _rfef_section(xi: float) -> list[str]:
    """Bar pool: how accurate is the 1X2 of the Primera RFEF group 1 model?"""
    a = rfef_accuracy(xi)
    if a is None:
        return []
    since, n, model, home = date.fromisoformat(a["since"]), a["n"], a["model"], a["always_home"]
    return [
        "## Bar pool: Primera RFEF group 1 1X2",
        "",
        f"Temporal validation since {since.isoformat()} ({n} matches). Dixon-Coles model with that league only "
        "(no odds). Rule used: home side unless the model makes the away side a clear favourite (P(2) − P(1) > "
        "0.10); never a draw. With this sample ±4 points are noise.",
        "",
        "| Strategy | 1X2 accuracy |",
        "|---|---|",
        f"| **Rule used** (model, home unless clear away favourite) | {model:.1%} |",
        f"| Model, most likely outcome | {a['model_argmax']:.1%} |",
        f"| Home side always wins | {home:.1%} |",
        f"| Most frequent outcome to date | {a['most_frequent']:.1%} |",
        "",
    ]


def _espn_sections(xi: float) -> list[str]:
    from frp.model.knockout import SCORED_AT_90
    from frp.evaluation import espn_predictions, evaluate, evaluate_fixed
    from frp.sources.espn import load
    lines = []
    for comp in ESPN_START:
        if not (ESPN / comp).exists():
            continue
        train = training_for(comp)
        all_matches = load(ESPN / comp)
        rounds = KICKTIPP_ROUNDS[comp]
        kicktipp_matches = [p for p in all_matches if rounds is None or p.round in rounds]
        preds = espn_predictions(train, kicktipp_matches, since=ESPN_BACKTEST_START, xi=xi)
        if not preds:
            continue
        lines += [
            f"## {comp} (" + ("result at 90'" if comp in SCORED_AT_90 else "result after extra time and penalties")
            + ", as Kicktipp scores it)",
            "",
            f"Since {ESPN_BACKTEST_START.isoformat()}, {len(preds)} matches"
            + (" (round of 32 onwards only)" if rounds else "") + ". Model only: ESPN doesn't keep the odds of past "
            "matches (we're saving them from now on). Joint model LaLiga + Champions + Copa + 10 European leagues"
            + (" + Segunda" if comp in SEGUNDA_COMPETITIONS else "") + ", with a goal level per competition.",
            "",
            "| Strategy | 1X2 accuracy | Exact | Points/match | 1X2 log-loss |",
            "|---|---|---|---|---|",
            _row("Model", evaluate(preds, 1.0)),
            _row("Fixed: 2-1 to the home side", evaluate_fixed(preds, (2, 1))),
            _row("Fixed: 1-1", evaluate_fixed(preds, (1, 1))),
            "",
        ]
    return lines


def cmd_backtest() -> None:
    from frp.evaluation import choose_weight, evaluate, evaluate_naive, evaluate_production, predictions, split
    xi = read_config().get("xi", 0.0019)
    preds = predictions(history(), since=BACKTEST_START, xi=xi)
    selection, test = split(preds, EVALUATION_CUTOFF)
    weight, sel_results = choose_weight(selection)
    # Champions/Copa: ESPN doesn't keep historical odds, so they inherit LaLiga's weight
    from frp.config import write_model_config
    write_model_config(CONFIG, weight, xi)  # keeps the drift alarm's factors
    today = datetime.now(timezone.utc).date().isoformat()
    lines = [
        "# Model evaluation (LaLiga)",
        "",
        f"Generated on {today} with `python -m frp backtest`. Temporal validation: each week the model is fitted only "
        "with earlier matches. Prediction = score with maximum expected points (win 2/3/6, draw 3/6). "
        "Odds: pre-match average (`Avg`), the same ones available in production.",
        "",
        f"- **Weight selection** model/market: 2025/26 season ({len(selection)} matches) → model weight **{weight}** "
        "(used when a match has no goal odds).",
        f"- **Measurement** (out of sample): 2026/27 season to date ({len(test)} matches), not used to choose anything.",
        "",
        "## Out-of-sample measurement (2026/27)",
        "",
        "| Strategy | 1X2 accuracy | Exact | Points/match | 1X2 log-loss |",
        "|---|---|---|---|---|",
        _row("Model only (weight 1)", evaluate(test, 1.0)),
        _row("Market only (weight 0)", evaluate(test, 0.0)),
        _row(f"Blend (model weight {weight:.1f}): previous production", evaluate(test, weight)),
        _row("**Production: 1X2 + over/under 2.5 when there are goal odds, else the blend**",
             evaluate_production(test, weight)),
        _row("Naive: 2-1 to the favourite, 1-1 if no odds", evaluate_naive(test)),
        "| Adrián on Kicktipp (this season, LaLiga + Champions) | 60.0% | 11.7% | ≈1.8 (estimated) | – |",
        "",
        "Adrián's row is not computed on the same matches: it comes from his Kicktipp stats and includes the "
        "Champions League. His points per match are estimated from his percentages: 6×11.7% + 3×12.9% + ~2.05×35.4% ≈ 1.8. "
        "It's a reference, not an exact comparison. With ~150 matches, differences of ±0.1 pts/match are noise.",
        "",
        "## Weight selection (2025/26, in sample)",
        "",
        "| Model weight | 1X2 accuracy | Exact | Points/match | 1X2 log-loss |",
        "|---|---|---|---|---|",
        *[_row(f"{w:.1f}", r) for w, r in sel_results.items()],
        "",
    ]
    lines += _trial_section(selection, test, weight)
    lines += _espn_sections(xi)
    lines += _rfef_section(xi)
    EVALUATION.write_text("\n".join(lines))
    print(f"Weight chosen in 2025/26: {weight:.1f}. Out of sample (2026/27), production: "
          f"{evaluate_production(test, weight).mean_points:.2f} pts/match. See {EVALUATION}")


def _bsd_context(comp: str, matches: list) -> dict:
    """Fresh BSD lineups and odds for these matches; empty if there's no key or it fails (we carry on without them)."""
    from frp.sources.bsd import bsd_context
    bsd = bsd_client()
    if not bsd or not matches:
        return {}
    try:
        return bsd_context(bsd, comp, [(p.home, p.away, p.start_utc) for p in matches], bsd_records())
    except Exception as e:
        print(f"{comp}: no BSD data ({type(e).__name__}: {e})")
        return {}
    finally:
        bsd.close()


_LALIGA_ODDS: dict = {}  # the ones LaLiga uses in this run; the bar pool uses the same
_LALIGA_GOAL_ODDS: dict = {}  # over/under 2.5 odds LaLiga uses in this run (same pairing as the 1X2)
_LALIGA_FITS: dict = {}  # LaLiga-only model of this run (LaLiga and the bar pool share it)


def _laliga_fit(hist, ref_date, xi):
    from frp.model.dixon_coles import fit
    key = (ref_date, xi, len(hist))
    if key not in _LALIGA_FITS:
        _LALIGA_FITS[key] = fit(hist, ref_date=ref_date, xi=xi)
    return _LALIGA_FITS[key]


def _set_lineups(data: dict, ctx: dict, base_source: str) -> None:
    """BSD lineup and where each match's odds come from (so it can be evaluated later)."""
    for p in data["matches"]:
        c = ctx.get((p["home"], p["away"]))
        p["lineup"] = c["lineup"] if c else None
        p["odds_source"] = "bsd" if c and c["odds"] else (base_source if p.get("odds") else None)


# Premier League tab: only the Boxing Day round (Adrián's pool plays it), removed after 27 Dec. Its fixtures are the
# ones already in premier.json; every run refreshes BSD odds and lineups (predicted, then confirmed).
PREMIER_UNTIL = datetime(2026, 12, 28, tzinfo=timezone.utc)


def _predict_premier(now) -> int:
    from types import SimpleNamespace

    from frp.model.dixon_coles import matrix
    from frp.prediction import _entry, _iso, write_json_atomic
    from frp.sources.bsd import LEAGUES
    from frp.sources.couk import load_matches
    path = OUTPUT.with_name("premier.json")
    if now >= PREMIER_UNTIL or not path.exists():
        return 0
    old = json.loads(path.read_text())["matches"]
    hist = load_matches([RAW / "europe" / "E0_2627.csv"], normalizer=str.strip)
    LEAGUES.setdefault("Premier", 1)
    starts = [datetime.fromisoformat(p["start_utc"].replace("Z", "+00:00")) for p in old]
    ctx = _bsd_context("Premier", [SimpleNamespace(home=p["home"], away=p["away"], start_utc=s)
                                   for p, s in zip(old, starts)])
    out = []
    for p, start in zip(old, starts):
        c = ctx.get((p["home"], p["away"])) or {}
        odds = c.get("odds") or (tuple(p["odds"][k] for k in ("1", "X", "2")) if p.get("odds") else None)
        lh, la, rho = p["lambda"]["home"], p["lambda"]["away"], p["rho"]
        e = _entry(p["id"], start, p["home"], p["away"], p.get("matchday"), matrix(lh, la, rho), lh, la, rho,
                   odds, p["model_weight"], hist, goal_odds=c.get("goal_odds"), with_draw=False)  # draw levels: LaLiga's
        e["lineup"] = c.get("lineup")
        e["odds_source"] = "bsd" if odds else None
        out.append(e)
    write_json_atomic({"updated": _iso(now), "competition": "Premier", "matches": out}, path)
    return len(out)


def _predict_laliga(now, hist, cfg) -> int:
    from datetime import timedelta

    from frp.config import secret
    from frp.prediction import predict, write_json_atomic
    from frp.sources.fdorg import matches_from_fixtures, upcoming_goal_odds, upcoming_matches, upcoming_odds

    token = secret("FOOTBALL_DATA_ORG_TOKEN")
    matches = upcoming_matches(token) if token else matches_from_fixtures(RAW / "fixtures.csv")
    matches = [p for p in matches if p.start_utc > now - timedelta(hours=2)]
    model = _laliga_fit(hist, now.date(), cfg["xi"])  # LaLiga only: it's the model measured in the backtest
    odds, goal_odds = upcoming_odds(RAW / "fixtures.csv"), upcoming_goal_odds(RAW / "fixtures.csv")
    ctx = _bsd_context("LaLiga", matches)
    for key, c in ctx.items():  # BSD odds: fresher (they reflect lineups and absences)
        if c["odds"]:
            odds[key] = c["odds"]
            if c["goal_odds"]:
                goal_odds[key] = c["goal_odds"]
            else:  # don't mix BSD 1X2 with over/under from another source in the trial model
                goal_odds.pop(key, None)
    _LALIGA_ODDS.clear()
    _LALIGA_ODDS.update(odds)
    _LALIGA_GOAL_ODDS.clear()
    _LALIGA_GOAL_ODDS.update(goal_odds)
    data = predict(model, matches, odds, cfg["model_weight"], hist, now=now, goal_odds=goal_odds,
                   goal_factor=cfg.get("goal_factor", 1.0), draw_factor=cfg.get("draw_factor", 1.0))
    _add_previews(data)
    _set_lineups(data, ctx, "co.uk")
    _add_news(data)
    write_json_atomic(data, OUTPUT)
    return len(matches)


def _predict_espn(comp, now, train, cfg, model=None) -> int:
    from datetime import timedelta

    from frp.model.dixon_coles import fit
    from frp.prediction import predict_espn, write_json_atomic
    from frp.sources.espn import load

    all_matches = load(ESPN / comp)
    rounds = KICKTIPP_ROUNDS[comp]
    upcoming = [p for p in all_matches if p.start_utc > now - timedelta(hours=2) and not p.finished
                and p.start_utc < now + timedelta(days=10) and (rounds is None or p.round in rounds)]
    model = model or fit(train, ref_date=now.date(), xi=cfg["xi"])
    from dataclasses import replace
    ctx = _bsd_context(comp, upcoming)
    upcoming = [replace(p, odds=ctx[(p.home, p.away)]["odds"])
                if ctx.get((p.home, p.away), {}).get("odds") else p for p in upcoming]
    goal_odds = {k: c["goal_odds"] for k, c in ctx.items() if c.get("odds") and c.get("goal_odds")}
    data = predict_espn(model, upcoming, all_matches, cfg["model_weight"], train[train["competition"] == comp],
                        comp, now=now, goal_odds=goal_odds)
    _set_lineups(data, ctx, "espn")
    _add_cup_previews(data, comp, train, now.date())
    _add_news(data)
    write_json_atomic(data, OUTPUT.with_name(f"{comp.lower()}.json"))
    return len(upcoming)


def _add_previews(data: dict) -> None:
    """Flashscore-style preview (phase X) for each LaLiga match; if it fails, the match goes out without one."""
    try:
        from frp.preview import csv_season, generate_preview, load_stats
        everything = load_stats(sorted(RAW.glob("SP1_*.csv")))
        # current season only: if there's no CSV for the new one yet, better no table than last year's
        season = everything[everything["season"] == csv_season(datetime.now(timezone.utc).date())]
    except Exception as e:
        print(f"Preview: could not load the data ({type(e).__name__}: {e})")
        return
    for p in data["matches"]:
        try:
            prob = (p["prob"]["1"], p["prob"]["X"], p["prob"]["2"])
            p["preview"] = generate_preview(p["home"], p["away"], everything, season, prob)
        except Exception as e:
            print(f"Preview {p['home']}-{p['away']}: ERROR {type(e).__name__}: {e}")


def _add_cup_previews(data: dict, comp: str, train, today) -> None:
    """Phase X v2: preview of each Champions League / Copa match; if it fails, the match goes out without one."""
    from frp.preview import cup_preview
    for p in data["matches"]:
        try:
            p["preview"] = cup_preview(p, comp, train, today)
        except Exception as e:
            print(f"Preview {p['home']}-{p['away']}: ERROR {type(e).__name__}: {e}")


def _add_news(data: dict) -> None:
    """Team news (absences, usual starters out) inside the preview, from the BSD lineup."""
    from frp.preview import add_news
    for p in data["matches"]:
        add_news(p)


def _predict_bar(now, hist, cfg) -> int:
    from frp.bar import build_bar
    from frp.config import secret
    from frp.model.dixon_coles import fit
    from frp.prediction import write_json_atomic
    from frp.sources.fdorg import matches_from_fixtures, upcoming_goal_odds, upcoming_matches, upcoming_odds

    from datetime import timedelta
    token = secret("FOOTBALL_DATA_ORG_TOKEN")
    matches = upcoming_matches(token) if token else matches_from_fixtures(RAW / "fixtures.csv")
    matches = [p for p in matches if p.start_utc > now - timedelta(hours=2)]
    try:  # if Primera RFEF fails, Madrid and Barça still go out
        rfef, df_rfef = rfef_data()
        rfef_model, accuracy = fit(df_rfef, ref_date=now.date(), xi=cfg["xi"]), rfef_accuracy(cfg["xi"])
    except Exception as e:
        print(f"Bar: no Primera RFEF data ({type(e).__name__}: {e})")
        rfef, rfef_model, accuracy = [], None, None
    if _LALIGA_ODDS:
        odds, goal_odds = dict(_LALIGA_ODDS), dict(_LALIGA_GOAL_ODDS)
    else:
        odds, goal_odds = upcoming_odds(RAW / "fixtures.csv"), upcoming_goal_odds(RAW / "fixtures.csv")
    data = build_bar(matches, _laliga_fit(hist, now.date(), cfg["xi"]), odds, cfg["model_weight"],
                     rfef, rfef_model, now, rfef_accuracy=accuracy, goal_odds=goal_odds)
    write_json_atomic(data, OUTPUT.with_name("bar.json"))
    return sum(a["pick"] is not None for a in data["bets"])


def cmd_predict() -> int:
    from frp.config import model_config
    now = datetime.now(timezone.utc)
    hist = history()
    cfg = model_config(CONFIG)
    failures = 0
    train_cache = {}

    def train(comp):  # only Champions/Copa need it; if it fails, LaLiga is already written
        key = comp in SEGUNDA_COMPETITIONS
        if key not in train_cache:
            train_cache[key] = training_for(comp)
        return train_cache[key]

    def joint_model(comp, xi):  # one fit per training set and xi (Champions and Copa share it if they can)
        from frp.model.dixon_coles import fit
        key = (comp in SEGUNDA_COMPETITIONS, xi)
        if key not in train_cache:
            train_cache[key] = fit(train(comp), ref_date=now.date(), xi=xi)
        return train_cache[key]

    tasks = [("LaLiga", lambda: _predict_laliga(now, hist, cfg["LaLiga"])),
             ("Bar", lambda: _predict_bar(now, hist, cfg["LaLiga"])),
             ("Premier", lambda: _predict_premier(now))]
    tasks += [(c, lambda c=c: _predict_espn(c, now, train(c), cfg[c], joint_model(c, cfg[c]["xi"])))
              for c in ESPN_START]
    for comp, task in tasks:
        try:
            print(f"{comp}: {task()} matches")
        except Exception as e:  # each competition on its own: one failure doesn't take down the others
            failures += 1
            print(f"{comp}: ERROR {type(e).__name__}: {e} (the previous JSON is kept)")
    paths = [OUTPUT.with_name(f"{c}.json") for c in ("laliga", "champions", "copa", "premier")]
    try:  # context only: European matches of each team in the 7 days before (doesn't change any prediction)
        from frp.europe_week import update as europe_week
        print(f"Europe this week: {europe_week(paths, now)} matches with a European match nearby")
    except Exception as e:  # not counted as a failure: the predictions are already written
        print(f"Europe this week: ERROR {type(e).__name__}: {e}")
    try:  # website only: the pool rivals' likely picks (needs the private pool data; Adrián's decision, 2026-12-24)
        from frp.rivals import update as rivals
        print(f"Rivals' likely picks: {rivals(paths, hist)} matches")
    except Exception as e:
        print(f"Rivals' likely picks: ERROR {type(e).__name__}: {e}")
    try:  # website only: crests of the teams and their streaks' opponents (ESPN logos, downloaded once)
        from frp.crests import update as crests
        have, missing = crests([*paths, OUTPUT.with_name("results.json")], OUTPUT.with_name("crests"))
        print(f"Crests: {have} teams" + (f", none for {', '.join(missing)}" if missing else ""))
    except Exception as e:
        print(f"Crests: ERROR {type(e).__name__}: {e}")
    try:  # website only: each logged pick against the result, with the match stats (results tab)
        from frp.results import update as results
        print(f"Results: {results(OUTPUT.with_name('results.json'), now)} matches")
    except Exception as e:
        print(f"Results: ERROR {type(e).__name__}: {e}")
    try:  # phase 5: the model's last pick before each match
        from frp.alerts import read_data
        from frp.picklog import update_log
        print(f"Model log: {update_log(read_data(), now)} upcoming matches")
    except Exception as e:
        failures += 1
        print(f"Model log: ERROR {type(e).__name__}: {e}")
    return 1 if failures else 0


def results(log: dict) -> dict:
    """Kicktipp result of each finished match of the model log: LaLiga from co.uk (same teams, ±1 day), the
    Champions League and Copa from ESPN by id."""
    from datetime import timedelta

    from frp.sources.espn import kicktipp_result, load
    out = {}
    hist = history()
    by_teams = {}
    for row in hist.itertuples():
        by_teams.setdefault((row.home, row.away), []).append((row.date, (int(row.home_goals), int(row.away_goals))))
    espn = {(c, p.id): p for c in ESPN_START if (ESPN / c).exists() for p in load(ESPN / c)}
    for key, r in log.items():
        comp = r["competition"]
        if comp == "LaLiga":
            start = datetime.fromisoformat(r["start_utc"].replace("Z", "+00:00")).date()
            hits = [res for d, res in by_teams.get((r["home"], r["away"]), []) if abs(d - start) <= timedelta(days=1)]
            if hits:
                out[key] = hits[0]
        elif (p := espn.get((comp, r["id"]))) and p.finished and (res := kicktipp_result(p)):
            out[key] = res
    return out


def cmd_compare(telegram: bool = False) -> int:
    from datetime import timedelta

    from frp.compare import MINE, build_rows, read_mine, report
    from frp.picklog import read_log
    now = datetime.now(timezone.utc)
    mine = read_mine()
    if not mine:
        print(f"Compare: no picks in {MINE} (the private repo isn't checked out?)")
        return 0
    log = read_log()
    rows, unmatched = build_rows(log, results(log), mine, now)
    today = now.date()
    text = report(rows, unmatched, week=today - timedelta(days=today.weekday() + 7))  # last week (Mon–Sun)
    if not telegram:  # in Actions the logs of a public repo are public: there it only goes to Telegram
        print(text)
    else:
        from frp.alerts import send_telegram
        from frp.config import secret
        token, chat = secret("TELEGRAM_BOT_TOKEN"), secret("TELEGRAM_CHAT_ID")
        if not (token and chat):
            print("Compare: TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID missing; not sent")
            return 1
        send_telegram(token, chat, text)
        print("Compare: summary sent to Telegram")
    return 0


def cmd_pool(matches_file: str | None, within_hours: float, telegram: bool) -> int:
    """Private: reads data/private/pool_picks.csv and pool_pairs.json. Only Telegram in Actions (public logs)."""
    import json
    from datetime import timedelta

    from frp import pool
    if not (pool.PICKS.exists() and pool.PAIRS.exists()):
        print("Pool: no private pool data (data/private/pool_picks.csv, pool_pairs.json); skipped")
        return 0
    now = datetime.now(timezone.utc)
    comps = ("laliga", "champions", "copa", "premier")  # premier: Boxing Day only, its file goes after 27 Dec
    files = [Path(matches_file)] if matches_file else [OUTPUT.parent / f"{c}.json" for c in comps]
    picks, pairs = pool.load_picks(), pool.load_pairs()
    double = tuple(pairs.get("double_points", []))  # private: "Home – Away" as on the website
    matches = []
    for f in files:
        if not f.exists():
            continue
        data = json.loads(f.read_text())
        comp = data.get("competition") or f.stem
        soon = {**data, "matches": [m for m in data.get("matches", [])
                                    if now <= datetime.fromisoformat(m["start_utc"].replace("Z", "+00:00"))
                                    <= now + timedelta(hours=within_hours)]}
        matches += pool.matches_from_site(soon, comp, double)
    if not matches:
        print("Pool: no matches in the window; nothing to plan")
        return 0
    rivals = [p for v in pairs["rivals"].values() for p in v]
    from frp.rivals import likely
    model = pool.rival_model(picks, history(), rivals)
    plan = pool.plan(matches, picks, pairs, model)
    text = pool.report(plan, pairs, [likely(model, m.p1x2) for m in matches])
    if not telegram:
        print(text)
        return 0
    from frp.alerts import send_telegram
    from frp.config import secret
    token, chat = secret("TELEGRAM_BOT_TOKEN"), secret("TELEGRAM_CHAT_ID")
    if not (token and chat):
        print("Pool: TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID missing; not sent")
        return 1
    send_telegram(token, chat, text)
    print("Pool: plan sent to Telegram")
    return 0


DRIFT_DOC = Path("docs/DRIFT.md")


def _logged_rates(results_path: Path) -> dict:
    """Draw and home-win rates, expected (our logged 1X2) and actual, per competition other than LaLiga."""
    try:
        rounds = json.loads(Path(results_path).read_text()).get("rounds", [])
    except (OSError, ValueError):
        return {}
    by: dict[str, list] = {}
    for m in (m for r in rounds for m in r.get("matches", [])):
        if m.get("competition") != "LaLiga" and m.get("p") and m.get("result"):
            by.setdefault(m["competition"], []).append(m)
    out = {}
    for comp, ms in sorted(by.items()):
        res = [tuple(int(x) for x in m["result"].split("-")) for m in ms]
        out[comp] = {"n": len(ms), "draws_expected": sum(m["p"][1] for m in ms) / len(ms),
                     "draws_actual": sum(a == b for a, b in res) / len(ms),
                     "home_expected": sum(m["p"][0] for m in ms) / len(ms),
                     "home_actual": sum(a > b for a, b in res) / len(ms)}
    return out


def cmd_drift(telegram: bool = False, now: datetime | None = None, config_path: Path = CONFIG,
              drift_doc: Path = DRIFT_DOC, results_path: Path = OUTPUT.with_name("results.json")) -> int:
    """Weekly (Mondays): docs/DRIFT.md always; data/config.json and Telegram only when a factor changes."""
    from frp import drift, evaluation
    from frp.config import model_config, set_drift_factors
    now = now or datetime.now(timezone.utc)
    today = now.date()
    season_start = date(today.year if today.month >= 7 else today.year - 1, 7, 1)
    current = model_config(config_path)["LaLiga"]
    rows = drift.season_rows(evaluation.predictions(history(), since=season_start, xi=current["xi"]))
    decision = drift.decide(rows, current)
    text = drift.report(decision, drift.biases(rows) if rows else {}, _logged_rates(results_path), previous=current)
    print(text)
    if decision.changed:
        set_drift_factors(config_path, "LaLiga", decision.goal_factor, decision.draw_factor)
    header = ("# Drift alarm (weekly)\n\nWritten by `python -m frp drift` every Monday, newest first; the rules are in "
              "`frp/drift.py`.\n")
    old = drift_doc.read_text() if drift_doc.exists() else ""
    older = old[len(header):] if old.startswith(header) else ""
    section = f"\n## {today.isoformat()}\n\n" + "\n".join(f"{line}  " for line in text.splitlines()) + "\n"
    drift_doc.write_text(header + section + older)
    if telegram and decision.changed:
        from frp.alerts import send_telegram
        from frp.config import secret
        token, chat = secret("TELEGRAM_BOT_TOKEN"), secret("TELEGRAM_CHAT_ID")
        if token and chat:
            send_telegram(token, chat, text)
        else:
            print("Drift: TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID missing; not sent")
    return 0


def cmd_alert() -> int:
    from frp import alerts
    from frp.config import secret
    return alerts.alert(cmd_predict, datetime.now(timezone.utc),
                        secret("TELEGRAM_BOT_TOKEN"), secret("TELEGRAM_CHAT_ID"))


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "update":
        return cmd_update()
    elif args.command == "predict":
        return cmd_predict()
    elif args.command == "backtest":
        cmd_backtest()
    elif args.command == "alert":
        return cmd_alert()
    elif args.command == "compare":
        return cmd_compare(args.telegram)
    elif args.command == "drift":
        return cmd_drift(args.telegram)
    elif args.command == "pool":
        return cmd_pool(args.matches, args.within_hours, args.telegram)
    return 0
