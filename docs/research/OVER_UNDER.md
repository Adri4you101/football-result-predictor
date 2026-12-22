# Over/under 2.5 odds in the prediction (experiment)

Generated with `experiments/overunder/compare.py`. LaLiga + 10 European leagues since July 2024, production walk-forward against the parameter-free trial model (1X2 + over/under 2.5 average odds) and the mean of both.

| Group | Matches | Production pts/match | Variant | Δ pts/match [95% CI] |
|---|---|---|---|---|
| all leagues, all seasons | 8290 | 1.662 | trial (1X2 + over/under odds) | +0.009 [-0.017; +0.037] |
| all leagues, all seasons | 8290 | 1.662 | half (mean of both) | +0.003 [-0.016; +0.022] |
| LaLiga, all seasons | 911 | 1.796 | trial (1X2 + over/under odds) | +0.025 [-0.066; +0.113] |
| LaLiga, all seasons | 911 | 1.796 | half (mean of both) | +0.007 [-0.055; +0.069] |
| all leagues, 2024/25 | 3452 | 1.689 | trial (1X2 + over/under odds) | +0.005 [-0.039; +0.050] |
| all leagues, 2024/25 | 3452 | 1.689 | half (mean of both) | -0.006 [-0.039; +0.026] |
| all leagues, 2025/26 | 3424 | 1.651 | trial (1X2 + over/under odds) | -0.004 [-0.047; +0.040] |
| all leagues, 2025/26 | 3424 | 1.651 | half (mean of both) | +0.010 [-0.019; +0.039] |
| all leagues, 2026/27 | 1414 | 1.625 | trial (1X2 + over/under odds) | +0.050 [-0.014; +0.115] |
| all leagues, 2026/27 | 1414 | 1.625 | half (mean of both) | +0.006 [-0.038; +0.050] |

## Conclusion
Over 8,290 matches the over/under model is level with production (+0.009 pts/match, CI [−0.017; +0.037]); the
+0.26 seen on LaLiga 2026/27 alone was noise (all LaLiga seasons: +0.025 [−0.066; +0.113]). Mixing both adds nothing.
The market's goal line is already reflected in production through the 1X2 odds and the team goal rates. Production
unchanged; the trial model stays on the website as a second opinion.
