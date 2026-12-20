# xG in the LaLiga model (experiment)

Generated with `experiments/xg/compare.py`. BSD per-match xG paired with 1300 of 1302 LaLiga matches since 2023/24 (100%); 0 of them with xG estimated by BSD.
Calibration of BSD's xG: 1.52 home and 1.17 away per match, against 1.52 and 1.18 real goals; correlation xG–goals per team and match 0.59.


Training target = α·goals + (1−α)·xG (α = 1 is production). Weekly walk-forward; pick = expected-points maximum of the 50/50 model/market blend; results are always the real goals.

| Variant | 2025/26 pts/match | 2026/27 pts/match | 2026/27 log-loss (blend) | 2026/27 pts, model only |
|---|---|---|---|---|
| α = 1.0 | 1.842 | 1.728 | 0.9476 | 1.568 |
| α = 0.7 | 1.824 | 1.611 | 0.9490 | 1.531 |
| α = 0.5 | 1.787 | 1.586 | 0.9501 | 1.506 |
| α = 0.3 | 1.761 | 1.556 | 0.9514 | 1.469 |
| α = 0.0 | 1.716 | 1.630 | 0.9536 | 1.543 |
| α = 0.5, only BSD's real (not estimated) xG | 1.787 | 1.586 | 0.9501 | 1.506 |
| α = 0.5, xG rescaled to the season's goals | 1.787 | 1.593 | 0.9502 | 1.525 |
| α = 0.0, xG rescaled to the season's goals | 1.737 | 1.630 | 0.9537 | 1.543 |

**Chosen on 2025/26: α = 1.0.** Out of sample (2026/27, 162 matches): 1.728 vs 1.728 pts/match with goals, difference +0.000 [95% CI +0.000; +0.000].

## Decision (2026-12-20)
**Not adopted.** Every goals/xG mix gives fewer Kicktipp points than training on goals, in both seasons (2026/27:
1.556–1.630 against 1.728 pts/match) and with a worse log-loss, also for the model alone (without the odds) and with
the xG rescaled to the goals. BSD's xG is fine (real, not estimated; same average as the goals; correlation 0.59), so
it isn't a data problem: the odds (half of the blend) already carry that information and the model's time decay and
penalty were tuned on goals. Re-run at the end of the season by pushing the `experiment/xg` branch (the
`xg-experiment` workflow downloads the xG into the private Actions cache and rewrites this report).

