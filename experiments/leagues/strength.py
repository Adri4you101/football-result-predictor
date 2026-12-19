"""Phase 4 review: does a strength per league (teams pulled towards their league's level, learnt from the matches
between leagues) predict the Champions League and Copa better? Same weekly walk-forward as `python -m frp backtest`
(since 2024-07-01, model only, Kicktipp scoring). Paired bootstrap of the points difference.
Usage: .venv/bin/python experiments/leagues/strength.py"""
from functools import partial

import numpy as np

import frp.evaluation as ev
from frp.cli import ESPN, ESPN_BACKTEST_START, KICKTIPP_ROUNDS, training_for
from frp.kicktipp import best_prediction, points
from frp.model.dixon_coles import fit
from frp.model.market import prob_1x2
from frp.sources.espn import load


def run(comp: str, league_strength: bool):
    ev.fit = partial(fit, league_strength=league_strength)
    matches = [p for p in load(ESPN / comp) if KICKTIPP_ROUNDS[comp] is None or p.round in KICKTIPP_ROUNDS[comp]]
    preds = ev.espn_predictions(training_for(comp), matches, since=ESPN_BACKTEST_START)
    out = []
    for p in preds:
        m = ev.evaluated_matrix(p, 1.0)
        pick = best_prediction(m, max_goals=9 if p.extra_time else 5)[0]
        sign = 0 if p.actual[0] > p.actual[1] else 1 if p.actual[0] == p.actual[1] else 2
        pr = prob_1x2(m)
        out.append((points(pick, p.actual), int(np.argmax(pr)) == sign, -np.log(max(pr[sign], 1e-9))))
    return np.array(out, dtype=float)


rng = np.random.default_rng(0)
for comp in ("Champions", "Copa"):
    base, new = run(comp, False), run(comp, True)
    d = new[:, 0] - base[:, 0]
    boot = [rng.choice(d, len(d)).mean() for _ in range(5000)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    dl = new[:, 2] - base[:, 2]
    bl = [rng.choice(dl, len(dl)).mean() for _ in range(5000)]
    print(f"{comp} ({len(d)} matches)")
    print(f"  current:        {base[:, 0].mean():.3f} pts/match, 1X2 {base[:, 1].mean():.1%}, log-loss {base[:, 2].mean():.4f}")
    print(f"  league strength: {new[:, 0].mean():.3f} pts/match, 1X2 {new[:, 1].mean():.1%}, log-loss {new[:, 2].mean():.4f}")
    print(f"  points diff {d.mean():+.3f} [95% CI {lo:+.3f}; {hi:+.3f}]; log-loss diff {dl.mean():+.4f} "
          f"[{np.percentile(bl, 2.5):+.4f}; {np.percentile(bl, 97.5):+.4f}]")
