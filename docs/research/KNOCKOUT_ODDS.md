# Champions League and Copa: model/odds weight with BSD odds (2026-12-11)

Until now the Champions League and Copa inherited LaLiga's model/odds weight (0.5): ESPN deletes the odds once a
match is played, so we only had 18 Champions League matches with odds. BSD keeps the odds of finished matches, so
`experiments/knockouts/odds_weight.py` pairs every finished 2026/27 ESPN match with its BSD event and evaluates the
weights 0 … 1 with weekly temporal validation (output in `experiments/knockouts/odds_weight_output.md`).

Decision rule fixed before looking: only change the weight if the 1X2 log-loss difference against 0.5 has a 95%
interval excluding 0 and the points don't get worse.

## Results
- **Champions League, 90 matches (league phase 2026/27):** the 1X2 log-loss is lowest around weight 0.1–0.2
  (0.792 against 0.799 at 0.5), but no interval excludes 0 (e.g. 0.2: −0.007 [−0.027, +0.013]). Points are flat:
  1.84–1.97 pts/match across weights, ±0.1 of noise. **The weight stays at 0.5.**
- **Copa, 28 matches:** only first-round ties (not in Kicktipp) with very uneven teams. Not used to decide.
- **LaLiga, BSD against co.uk odds (151 matches with both):** BSD's implied 1X2 is slightly better (log-loss 0.925
  against 0.933, −0.007 [−0.019, +0.002]). Using BSD's odds when available (as production does) is at least as good.

Caveat: BSD's odds for finished matches are probably the last ones before kick-off; production reads them earlier,
so the measured value of the odds is an upper bound.

Repeat at the end of the league phase (≈144 matches) and after the knockouts, when Kicktipp rounds have odds too.
