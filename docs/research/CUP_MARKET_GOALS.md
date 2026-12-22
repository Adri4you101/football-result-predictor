# Champions League and Copa: market goals model against production (experiment)

Generated with `experiments/knockouts/market_goals.py`. Finished ESPN matches since July 2025 paired with BSD's odds (1X2 and over/under 2.5); only matches without extra time, where the market model would apply. Production = joint Dixon-Coles blended 50/50 with BSD's 1X2 (weekly temporal validation). BSD's odds of finished matches are probably the last before kick-off.

## Conclusion

- **Copa (99 matches, 90' result):** the market model has a much better exact-score log-likelihood (+0.133
  [+0.055; +0.221]) and 1X2 log-loss (0.861 vs 0.904), with the same points (+0.010, noise). **Adopted**: the Copa
  uses it when BSD has over/under odds, like LaLiga. Caveat: mostly early rounds with uneven teams, before
  Kicktipp's round of 32.
- **Champions League (118 matches without extra time, 108 of them 2026/27):** better log-likelihood (+0.065
  [+0.008; +0.124]) but fewer points (−0.127 [−0.263; +0.000], borderline). **Not adopted**; repeat after the
  knockouts. Knockout ties that can reach extra time keep production in any case.
- BSD has almost no odds for 2025/26 (10 Champions matches), so this is essentially this season only.

| Competition | Season | Matches | Production pts/match | Market pts/match | Δ pts/match [95% CI] | Exact % (prod / market) | Δ exact-score log-lik [95% CI] | 1X2 log-loss (prod / market) |
|---|---|---|---|---|---|---|---|---|
| Champions | all | 118 | 1.881 | 1.754 | -0.127 [-0.263; +0.000] | 7.6 / 6.8 | +0.0647 [+0.0083; +0.1240] | 0.8624 / 0.8431 |
| Champions | 2025/26 | 10 | 2.500 | 2.500 | +0.000 [+0.000; +0.000] | 10.0 / 10.0 | -0.0281 [-0.1785; +0.1346] | 0.7158 / 0.6718 |
| Champions | 2026/27 | 108 | 1.824 | 1.685 | -0.139 [-0.296; +0.000] | 7.4 / 6.5 | +0.0733 [+0.0118; +0.1365] | 0.8760 / 0.8589 |
| Copa | all | 101 | 1.950 | 1.960 | +0.010 [-0.297; +0.327] | 13.9 / 13.9 | +0.1332 [+0.0547; +0.2206] | 0.9012 / 0.8593 |
| Copa | 2026/27 | 99 | 1.929 | 1.939 | +0.010 [-0.313; +0.333] | 13.1 / 13.1 | +0.1321 [+0.0531; +0.2217] | 0.9036 / 0.8611 |
