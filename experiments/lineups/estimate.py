"""How much do goals change when usual starters are missing? (phase 3)

For each played 2026/27 match (LaLiga and Champions League) with a confirmed lineup in BSD:
- usual starters missing in attack (M/F) and defence (G/D) for each team, with the usual XI computed ONLY from
  earlier matches (at least 5);
- expected goals from the production model for that match (weekly temporal validation);
and fits by maximum likelihood: goals ~ Poisson(λ_model · exp(b_attack·own_missing_attack
+ b_defence·rival_missing_defence)). Usage: PYTHONPATH=. .venv/bin/python experiments/lineups/estimate.py
"""
import json
from datetime import date
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
from scipy.optimize import minimize

from frp.cli import ESPN, history, training
from frp.config import secret
from frp.evaluation import espn_predictions, predictions
from frp.lineups import missing, records, usual_xi
from frp.sources.bsd import BsdClient, similarity
from frp.sources.espn import load

MADRID = ZoneInfo("Europe/Madrid")
FOLDER = Path("data/raw/bsd")
MIN_PREVIOUS = 5


def events(comp):
    path = FOLDER / f"events_{comp}.json"
    if not path.exists():
        ev = BsdClient(secret("BZZOIRO_API_KEY")).events(comp, date(2026, 7, 1), date(2026, 12, 8), status="finished")
        path.write_text(json.dumps(ev, ensure_ascii=False))
    return json.loads(path.read_text())


def model_lambdas():
    """(date, home, away) -> (λ home, λ away) of the model, with temporal validation."""
    out = {}
    for p in predictions(history(), since=date(2026, 7, 1)):
        i, j = np.indices(p.matrix.shape)
        out[(p.date, p.home, p.away)] = ((p.matrix * i).sum(), (p.matrix * j).sum())
    ucl = [x for x in load(ESPN / "Champions") if x.start_utc.date() >= date(2026, 7, 1)]
    for p in espn_predictions(training(), ucl, since=date(2026, 7, 1)):
        i, j = np.indices(p.matrix.shape)
        out[(p.date, p.home, p.away)] = ((p.matrix * i).sum(), (p.matrix * j).sum())
    return out


def find(lams, e):
    day = e["_date"].date()
    candidates = [(k, v) for k, v in lams.items() if abs((k[0] - day).days) <= 1]
    best = max(candidates, key=lambda kv: min(similarity(kv[0][1], e["home_team"]), similarity(kv[0][2], e["away_team"])),
               default=None)
    if best and min(similarity(best[0][1], e["home_team"]), similarity(best[0][2], e["away_team"])) >= 0.55:
        return best[1]
    return None


def main():
    lams = model_lambdas()
    rows = []  # (goals, λ, own_missing_attack, rival_missing_defence)
    for comp in ("LaLiga", "Champions"):
        evs = events(comp)
        lineups = {int(p.stem): json.loads(p.read_text()) for p in (FOLDER / "lineups" / comp).glob("*.json")}
        regs = records(evs, lineups)
        for e in evs:
            a = lineups.get(e["id"])
            if not a or a.get("lineup_status") != "confirmed" or e.get("home_score") is None:
                continue
            from frp.lineups import _date
            e["_date"] = _date(e)
            lam = find(lams, e)
            if lam is None:
                continue
            out = {}
            ok = True
            for side in ("home", "away"):
                b = a["lineups"][side]
                previous = [r for r in regs if r["team"] == b["team_id"] and r["date"] < e["_date"]]
                if len(previous) < MIN_PREVIOUS:
                    ok = False
                    break
                usual = usual_xi(regs, b["team_id"], before=e["_date"])
                out[side] = missing(usual, {j["id"] for j in b["players"]})
            if not ok:
                continue
            rows.append((e["home_score"], lam[0], len(out["home"]["attack"]), len(out["away"]["defence"])))
            rows.append((e["away_score"], lam[1], len(out["away"]["attack"]), len(out["home"]["defence"])))
    y, lam, at, de = (np.array(c, dtype=float) for c in zip(*rows))
    print(f"{len(rows) // 2} usable matches; missing attackers per team and match: mean {at.mean():.2f}, "
          f"max {at.max():.0f}; missing defenders: mean {de.mean():.2f}")

    def nll(b):
        mu = lam * np.exp(b[0] * at + b[1] * de)
        return -(y * np.log(mu) - mu).sum()
    r = minimize(nll, [0.0, 0.0], method="BFGS")
    se = np.sqrt(np.diag(r.hess_inv))
    for name, b, s in (("own attack", r.x[0], se[0]), ("rival defence", r.x[1], se[1])):
        print(f"  {name}: b = {b:+.3f} ± {1.96 * s:.3f}  ->  factor per missing starter ×{np.exp(b):.3f} "
              f"[{np.exp(b - 1.96 * s):.3f}, {np.exp(b + 1.96 * s):.3f}]")
    print(f"  base calibration: actual/expected goals = {y.sum() / lam.sum():.3f}")


if __name__ == "__main__":
    main()
