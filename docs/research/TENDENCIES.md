# Team tendencies against the market (experiment)

Generated with `experiments/tendencies/compare.py`. Signals from the current season only; earlier seasons
only check whether following them would have paid off. Reference: production's market matrix (1X2 +
over/under 2.5 average odds). 13563 matches, 1729 in the test season (2026/27).

## 1. Does a team's "scores anyway" residual so far this season predict the next match?

Slope of (scored − P(scored)) in the next match on the pre-match signal (own scoring residual and the
rival's conceding residual, averaged). 1 = the tendency carries over fully, 0 = the odds already price it.

| Signal | Team-matches | Slope [95% CI] |
|---|---|---|
| season | 22764 | +0.008 [-0.063; +0.084] |
| last 5 | 22764 | -0.009 [-0.052; +0.037] |

## 2. Scoring tilt: chosen on 2023/24-2025/26, measured on 2026/27

| Signal | β | Selection Δ log-lik | Test Δ log-lik [95% CI] | Test Δ pts/match [95% CI] |
|---|---|---|---|---|
| season | +0.5 | -0.0002 | +0.0001 [-0.0011; +0.0013] | -0.001 [-0.023; +0.021] |
| last 5 | -0.5 | -0.0007 | -0.0007 [-0.0022; +0.0009] | +0.009 [-0.021; +0.038] |

## 3. Tired after a European match (1-4 days before)

European team names matched to our leagues: 94 (not matched, mostly clubs from other leagues: 94).

| Who is tired | Matches | Wins − odds' P(win) [95% CI] | Goals − odds' expected [95% CI] |
|---|---|---|---|
| home side | 846 | +0.017 [-0.012; +0.047] | -0.015 [-0.101; +0.074] |
| away side | 741 | +0.000 [-0.033; +0.033] | -0.005 [-0.091; +0.079] |
| home side, 2026/27 only | 130 | +0.036 [-0.037; +0.110] | |
| away side, 2026/27 only | 122 | +0.099 [+0.018; +0.179] | |
| home side, LaLiga only | 104 | -0.011 [-0.101; +0.070] | |
| away side, LaLiga only | 100 | +0.029 [-0.063; +0.122] | |

Fatigue tilt (tired side's goals ×e^−β): β chosen +0.05, selection Δ log-lik -0.0001; test Δ log-lik -0.0013 [-0.0026; +0.0001], Δ pts/match -0.006 [-0.021; +0.008].
## Conclusion
- **"Scores anyway"**: how much more (or less) often a team has scored than the odds expected so far this season
  does not predict whether it scores in the next match beyond the odds (slope +0.008 [−0.063; +0.084] with the
  season's signal, −0.009 with the last 5). Following it changes nothing on the test season. The odds of the next
  match already move with the team's season.
- **Tired after Europe**: teams with a European match 1-4 days before do not do worse than the odds expect, at home
  or away, in every league or in LaLiga alone. In 2026/27 alone tired away sides even won more than expected
  (+0.099), the opposite of fatigue: noise among several cuts. The odds already price the rotation and the fatigue.
- Not adopted. Both ideas are real football facts, but the bookmakers' odds already carry them, so a model built on
  the odds gains nothing by adding them again.
