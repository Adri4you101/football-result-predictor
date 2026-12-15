"""Knockout dry run: real 2025/26 ties replayed as if they were upcoming.

For each match, "now" is 1 h before kick-off: the model only sees earlier matches, the match itself loses its result
and only earlier matches can provide the first leg. Checks the JSON the website reads and writes it to an output folder
so the website can be rendered with it.

Usage (from the repo root):
    PYTHONPATH=. .venv/bin/python experiments/knockouts/dry_run.py [output folder]
"""
import json
import sys
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path

from frp.cli import ESPN, training
from frp.config import model_config
from frp.kicktipp import points
from frp.model.dixon_coles import fit, lambdas
from frp.model.knockout import SCORED_AT_90
from frp.prediction import predict_espn
from frp.sources.espn import kicktipp_result, load

# (competition, date, home, expected type, expected extra_time, why). The Copa is scored at 90': never extra time.
CASES = [
    ("Copa", date(2026, 1, 13), "Real Sociedad", "single", None, "single match that went to penalties"),
    ("Copa", date(2026, 1, 14), "Albacete", "single", None, "single match, second-tier side against Real Madrid"),
    ("Copa", date(2026, 2, 12), "Atlético de Madrid", "first_leg", None, "Copa semi-final, first leg"),
    ("Copa", date(2026, 3, 3), "Barcelona", "second_leg", None, "Copa semi-final, second leg after 0-4"),
    ("Copa", date(2026, 4, 18), "Atlético de Madrid", "final", None, "Copa final (neutral), went to penalties"),
    ("Champions", date(2026, 3, 11), "Real Madrid", "first_leg", None, "round of 16, first leg"),
    ("Champions", date(2026, 3, 17), "Manchester City", "second_leg", 3, "round of 16, second leg after 3-0"),
    ("Champions", date(2026, 3, 17), "Sporting CP", "second_leg", 3, "second leg after 0-3 that went to extra time"),
    ("Champions", date(2026, 5, 30), "Paris Saint-Germain", "final", 0, "Champions League final (neutral), penalties"),
]


def blank(m):
    return replace(m, status="SCHEDULED", home_goals=None, away_goals=None, home_penalties=None,
                   away_penalties=None, goals90=None)


def main(out: Path) -> int:
    train = training()
    cfg = model_config(Path("data/config.json"))
    everything = {c: load(ESPN / c) for c in ("Champions", "Copa")}
    outputs = {"champions": [], "copa": []}
    problems = 0
    print("| Match | Type | First leg | Extra time if diff | P(1/X/2) | Pick | Actual (Kicktipp) | Pts | Checks |")
    print("|---|---|---|---|---|---|---|---|---|")
    for comp, day, home, exp_type, exp_et, why in CASES:
        target = next(m for m in everything[comp] if m.start_utc.date() == day and m.home == home)
        now = target.start_utc - timedelta(hours=1)
        before = [m for m in everything[comp] if m.start_utc < now]
        upcoming = blank(target)
        model = fit(train, ref_date=now.date(), xi=cfg[comp]["xi"])
        d = predict_espn(model, [upcoming], before + [upcoming], cfg[comp]["model_weight"],
                         train[train["competition"] == comp], comp, now=now)
        p = d["matches"][0]
        k = p["knockout"]
        pick = tuple(map(int, p["best"]["score"].split("-")))
        actual = kicktipp_result(target)
        checks = []
        if k["type"] != exp_type:
            checks.append(f"type {k['type']} != {exp_type}")
        if k["extra_time"] != exp_et:
            checks.append(f"extra_time {k['extra_time']} != {exp_et}")
        if p["scored_after"] != ("90" if comp in SCORED_AT_90 else "penalties"):
            checks.append("scored_after")
        if comp not in SCORED_AT_90 and exp_type in ("single", "final") and (p["prob"]["X"] > 1e-6 or pick[0] == pick[1]):
            checks.append("a draw is possible in a single match")
        if exp_type == "first_leg" and p["prob"]["X"] < 0.1:
            checks.append("first leg without draws")
        if exp_type == "second_leg" and not k["first_leg"]:
            checks.append("first leg not found")
        if exp_type == "final":
            nh = lambdas(model, target.home, target.away, comp, neutral=True)
            if abs(nh[0] - p["lambda"]["home"]) > 1e-3:
                checks.append("final not neutral")
        problems += bool(checks)
        prob = "/".join(f"{p['prob'][x]:.0%}" for x in ("1", "X", "2"))
        print(f"| {target.home}–{target.away} ({why}) | {k['type']} | {k['first_leg'] or '–'} | {k['extra_time']} | "
              f"{prob} | {p['best']['score']} | {actual[0]}-{actual[1]} | {points(pick, actual)} | "
              f"{'OK' if not checks else '; '.join(checks)} |")
        outputs[comp.lower()].append(p)
    out.mkdir(parents=True, exist_ok=True)
    for comp, matches in outputs.items():
        (out / f"{comp}.json").write_text(json.dumps({"updated": "2026-12-11T12:00:00Z", "competition": comp,
                                                      "matches": matches}, ensure_ascii=False, indent=1))
    print(f"\n{len(CASES) - problems}/{len(CASES)} cases OK. JSON written to {out}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("experiments/knockouts/dry_run_output")))
