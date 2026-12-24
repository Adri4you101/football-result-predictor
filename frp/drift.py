"""Drift alarm (weekly): is the LaLiga production model wrong in the same direction, again and again?

On every finished LaLiga match of the season, rebuilt with the backtest's walk-forward (each match only sees what
was known before it), the **uncorrected** production prediction (market goals model, 1X2 blend) is compared with
what happened: goals per match, draw rate, home-win rate and points against the expected points it claimed.

A correction is applied only when both hold (one bad weekend never moves the model):
- the bias's 95% bootstrap interval excludes 0, and
- the factor chosen on the season's first two thirds improves the exact-score likelihood on the last third.
Factors: goal_factor (λ × g before the blend) and draw_factor (draws × d after it), bounded to [0.85, 1.15];
measured on the uncorrected model every week, so a bias that goes away takes its factor back to 1.0. Half steps:
the factor applied is halfway between 1 and the one the first two thirds ask for (that one overshoots on noisy
samples); a real bias keeps asking week after week, so the correction still gets there.
"""
from dataclasses import dataclass, field
from datetime import date
from typing import NamedTuple

import numpy as np

from frp.kicktipp import best_prediction, points
from frp.model.dixon_coles import matrix
from frp.model.knockout import adjust_draws
from frp.model.market import blend, market_goals_params

GRID = np.round(np.arange(0.85, 1.1501, 0.025), 3)
MIN_ROWS = 60
CAP = 10
_I, _J = np.indices((CAP + 1, CAP + 1))


class Row(NamedTuple):
    date: date
    lh: float
    la: float
    rho: float
    p_market: tuple[float, float, float]
    actual: tuple[int, int]


@dataclass
class Decision:
    goal_factor: float
    draw_factor: float
    changed: bool
    n: int
    reasons: list[str] = field(default_factory=list)


def season_rows(preds) -> list[Row]:
    """Backtest Predictions → rows with the production market-goals parameters (matches without goal odds skipped)."""
    out = []
    for p in preds:
        params = market_goals_params(p.p_market, p.p_over25) if (p.p_market and p.p_over25) else None
        if params:
            out.append(Row(p.date, *params, tuple(p.p_market), tuple(p.actual)))
    return sorted(out, key=lambda r: r.date)


def row_matrix(r: Row, goal_factor: float = 1.0, draw_factor: float = 1.0, model_weight: float = 0.5) -> np.ndarray:
    """Same order as frp.prediction._entry: λ × goal factor, blend with the 1X2 odds, draws × draw factor."""
    m = blend(matrix(r.lh * goal_factor, r.la * goal_factor, r.rho), r.p_market, model_weight)
    return adjust_draws(m, draw_factor) if draw_factor != 1.0 else m


def _loglik(rows, g, d) -> float:
    return float(np.mean([np.log(max(row_matrix(r, g, d)[min(r.actual[0], CAP), min(r.actual[1], CAP)], 1e-12))
                          for r in rows]))


def _ci(x: np.ndarray, seed: int = 7) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    means = [x[rng.integers(0, len(x), len(x))].mean() for _ in range(2000)]
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(lo), float(hi)


def biases(rows: list[Row], goal_factor: float = 1.0, draw_factor: float = 1.0) -> dict[str, dict]:
    """expected / actual means and the actual − expected difference with its 95% interval."""
    cols = {k: ([], []) for k in ("goals", "draws", "home", "points")}
    for r in rows:
        m = row_matrix(r, goal_factor, draw_factor)
        a = r.actual
        cols["goals"][0].append(float((m * (_I + _J)).sum()))
        cols["goals"][1].append(a[0] + a[1])
        cols["draws"][0].append(float(np.trace(m)))
        cols["draws"][1].append(float(a[0] == a[1]))
        cols["home"][0].append(float(np.tril(m, -1).sum()))
        cols["home"][1].append(float(a[0] > a[1]))
        pick, ep = best_prediction(m)
        cols["points"][0].append(ep)
        cols["points"][1].append(points(pick, a))
    out = {}
    for k, (exp, act) in cols.items():
        diff = np.array(act, float) - np.array(exp, float)
        lo, hi = _ci(diff)
        out[k] = {"expected": float(np.mean(exp)), "actual": float(np.mean(act)), "diff": float(diff.mean()),
                  "lo": lo, "hi": hi}
    return out


def _half_step(x: float) -> float:
    """Halfway between 1 and x, on the grid."""
    return float(GRID[np.argmin(np.abs(GRID - (1 + (x - 1) / 2)))])


def _significant(b: dict) -> bool:
    return b["lo"] > 0 or b["hi"] < 0


def decide(rows: list[Row], current: dict) -> Decision:
    g_now, d_now = float(current.get("goal_factor", 1.0)), float(current.get("draw_factor", 1.0))
    if len(rows) < MIN_ROWS:
        return Decision(1.0, 1.0, (g_now, d_now) != (1.0, 1.0), len(rows),
                        [f"too few matches this season ({len(rows)} < {MIN_ROWS}): no correction"])
    b = biases(rows)  # always on the uncorrected model
    cut = len(rows) * 2 // 3
    train, check = rows[:cut], rows[cut:]
    reasons = []
    g = _half_step(max(GRID, key=lambda x: _loglik(train, x, 1.0)))
    if not _significant(b["goals"]):
        g, why = 1.0, "goals: no clear bias"
    elif g == 1.0 or _loglik(check, g, 1.0) <= _loglik(check, 1.0, 1.0):
        g, why = 1.0, "goals: biased, but no factor helps on the latest matches"
    else:
        why = f"goals: ×{g:.3f} (better on the latest {len(check)} matches)"
    reasons.append(why)
    d = _half_step(max(GRID, key=lambda x: _loglik(train, g, x)))
    if not _significant(b["draws"]):
        d, why = 1.0, "draws: no clear bias"
    elif d == 1.0 or _loglik(check, g, d) <= _loglik(check, g, 1.0):
        d, why = 1.0, "draws: biased, but no factor helps on the latest matches"
    else:
        why = f"draws: ×{d:.3f} (better on the latest {len(check)} matches)"
    reasons.append(why)
    g, d = float(g), float(d)
    return Decision(g, d, (round(g, 3), round(d, 3)) != (round(g_now, 3), round(d_now, 3)), len(rows), reasons)


def report(decision: Decision, b: dict, others: dict | None = None, previous: dict | None = None) -> str:
    """The weekly text (Telegram when a factor changes; docs/EVALUATION.md always)."""
    lines = [f"Drift alarm — LaLiga, {decision.n} matches this season (production model, uncorrected):"]
    if decision.n:
        g, dr, h, p = b["goals"], b["draws"], b["home"], b["points"]
        lines += [f"• Goals: expected {g['expected']:.2f} goals per match, {g['actual']:.2f} happened "
                  f"({g['diff']:+.2f} [{g['lo']:+.2f}; {g['hi']:+.2f}])",
                  f"• Draws: expected {dr['expected']:.0%}, {dr['actual']:.0%} happened "
                  f"({dr['diff'] * 100:+.1f} pts [{dr['lo'] * 100:+.1f}; {dr['hi'] * 100:+.1f}])",
                  f"• Home wins: expected {h['expected']:.0%}, {h['actual']:.0%} happened",
                  f"• Points: expected {p['expected']:.2f} per match, got {p['actual']:.2f}"]
    for comp, o in (others or {}).items():
        lines.append(f"• {comp} ({o['n']} matches, report only): draws {o['draws_expected']:.0%} expected, "
                     f"{o['draws_actual']:.0%} happened; home wins {o['home_expected']:.0%} expected, "
                     f"{o['home_actual']:.0%} happened")
    prev = previous or {}
    lines.append("Decision: " + "; ".join(decision.reasons) + ".")
    if decision.changed:
        lines.append(f"From today: goals ×{decision.goal_factor:.3f} (was ×{float(prev.get('goal_factor', 1.0)):.3f}), "
                     f"draws ×{decision.draw_factor:.3f} (was ×{float(prev.get('draw_factor', 1.0)):.3f}).")
    else:
        lines.append(f"Nothing changes (goals ×{decision.goal_factor:.3f}, draws ×{decision.draw_factor:.3f}).")
    return "\n".join(lines)
