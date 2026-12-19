# Strength per league in the joint model (phase 4 review, 2026-12-19)

**Question.** In the joint model every team is pulled (L2 penalty) towards the same average, whatever its league,
so champions of weak leagues (Celtic, Olympiacos, PSV) come out close to the elite. Does pulling each team towards
its own league's strength — learnt from the matches between leagues — predict better?

**How.** `fit(..., league_strength=True)` in `frp/model/dixon_coles.py`: one strength s per league (LaLiga = 0),
each team's (attack, defence) pulled towards (s, −s); its league is that of its most recent league match.
Weekly walk-forward since 2024-07-01, model only, Kicktipp scoring, paired bootstrap
(`experiments/leagues/strength.py`).

Learnt strengths (fit of 19 Dec 2026): Premier League +0.35, Ligue 1 +0.15, Serie A +0.11, Bundesliga +0.10,
LaLiga 0, Primeira −0.13, Belgium −0.17, Turkey −0.19, Eredivisie −0.27, Scotland −0.30, Greece −0.45.
Celtic vs Barcelona on neutral ground: 1.36 → 1.03 expected goals.

| Competition | Matches | Current (pts/match) | With league strength | Difference [95% CI] | Log-loss |
|---|---|---|---|---|---|
| Champions League | 486 | 1.636 | 1.646 | +0.010 [−0.134; +0.154] | 0.904 → 0.914 |
| Copa (from the round of 32) | 82 | 1.854 | 1.768 | −0.085 [−0.244; +0.000] | 0.919 → 0.913 |

**Decision.** Not adopted: no gain in the Champions League (calibration slightly worse) and fewer points in the
Copa. The option stays in the code, off by default, so the test can be repeated at the end of the season.
