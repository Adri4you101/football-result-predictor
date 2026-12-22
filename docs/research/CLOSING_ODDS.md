# Closing odds against the early odds (experiment)

Generated with `experiments/closing/compare.py`. LaLiga, Segunda and 10 European co.uk leagues since July 2024, weekly walk-forward Dixon-Coles blended with the 1X2 odds. "Early" = co.uk's average odds collected on Friday afternoon (Tuesday for midweek), about when the app predicts; "closing" = average odds just before kick-off. Matches with both.

## Conclusion

- Closing odds are measurably **more accurate** than the early ones (exact-score log-likelihood +0.0025
  [+0.0018; +0.0033], 1X2 log-loss 0.976 → 0.974 over 9,397 matches), but the difference is too small to change the
  pick in almost any match: **no gain in Kicktipp points** (−0.011 pts/match [−0.025; +0.005]; LaLiga ±0.000,
  Premier −0.007). Pinnacle's closing odds, the sharpest, are the same.
- So there's no need to wait for the last minute to fill in Kicktipp: the Friday odds give the same picks.
- Side note: the market alone has a better log-likelihood than the 50/50 blend here (+0.007 early, +0.011 closing),
  yet not more points (−0.006 / +0.009, noise). Points are what the pool scores, so the blend stays (as decided in
  `MODELS.md`).

| Group | Matches | Variant | Pts/match | Δ pts/match vs production [95% CI] | Exact % | Δ exact-score log-lik [95% CI] | 1X2 log-loss |
|---|---|---|---|---|---|---|---|
| all leagues, all seasons | 9397 | production (early odds) | 1.651 | — | 11.5 | — | 0.9762 |
| all leagues, all seasons | 9397 | closing odds | 1.641 | -0.011 [-0.025; +0.005] | 11.4 | +0.0025 [+0.0018; +0.0033] | 0.9736 |
| all leagues, all seasons | 9397 | closing odds, model weight 0.3 | 1.666 | +0.015 [-0.005; +0.034] | 11.6 | +0.0068 [+0.0056; +0.0080] | 0.9694 |
| all leagues, all seasons | 9397 | Pinnacle closing odds | 1.635 | -0.016 [-0.031; -0.000] | 11.4 | +0.0026 [+0.0019; +0.0034] | 0.9735 |
| all leagues, all seasons | 9397 | early odds alone | 1.646 | -0.006 [-0.028; +0.017] | 11.6 | +0.0068 [+0.0051; +0.0084] | 0.9694 |
| all leagues, all seasons | 9397 | closing odds alone | 1.660 | +0.009 [-0.018; +0.035] | 11.6 | +0.0107 [+0.0085; +0.0129] | 0.9655 |
| LaLiga | 911 | production (early odds) | 1.796 | — | 14.2 | — | 0.9632 |
| LaLiga | 911 | closing odds | 1.796 | +0.000 [-0.058; +0.059] | 14.3 | +0.0025 [+0.0005; +0.0045] | 0.9606 |
| LaLiga | 911 | closing odds, model weight 0.3 | 1.802 | +0.007 [-0.055; +0.070] | 14.2 | +0.0072 [+0.0038; +0.0105] | 0.9560 |
| LaLiga | 911 | Pinnacle closing odds | 1.789 | -0.007 [-0.066; +0.054] | 14.2 | +0.0027 [+0.0005; +0.0048] | 0.9605 |
| LaLiga | 911 | early odds alone | 1.810 | +0.014 [-0.064; +0.095] | 14.7 | +0.0082 [+0.0035; +0.0129] | 0.9550 |
| LaLiga | 911 | closing odds alone | 1.749 | -0.047 [-0.134; +0.045] | 13.7 | +0.0123 [+0.0061; +0.0185] | 0.9508 |
| Premier League | 901 | production (early odds) | 1.549 | — | 10.8 | — | 1.0018 |
| Premier League | 901 | closing odds | 1.543 | -0.007 [-0.049; +0.037] | 10.4 | +0.0022 [+0.0000; +0.0043] | 0.9996 |
| Premier League | 901 | closing odds, model weight 0.3 | 1.556 | +0.007 [-0.049; +0.062] | 10.5 | +0.0034 [-0.0003; +0.0071] | 0.9984 |
| Premier League | 901 | Pinnacle closing odds | 1.538 | -0.011 [-0.053; +0.031] | 10.4 | +0.0019 [-0.0003; +0.0040] | 0.9999 |
| Premier League | 901 | early odds alone | 1.504 | -0.046 [-0.112; +0.019] | 10.2 | -0.0008 [-0.0068; +0.0050] | 1.0026 |
| Premier League | 901 | closing odds alone | 1.522 | -0.028 [-0.103; +0.050] | 10.2 | +0.0026 [-0.0048; +0.0098] | 0.9992 |
| all leagues, 2024/25 | 3907 | production (early odds) | 1.680 | — | 11.9 | — | 0.9733 |
| all leagues, 2024/25 | 3907 | closing odds | 1.668 | -0.012 [-0.038; +0.014] | 11.8 | +0.0028 [+0.0017; +0.0040] | 0.9705 |
| all leagues, 2024/25 | 3907 | closing odds, model weight 0.3 | 1.690 | +0.010 [-0.023; +0.044] | 12.2 | +0.0078 [+0.0060; +0.0098] | 0.9655 |
| all leagues, 2024/25 | 3907 | Pinnacle closing odds | 1.656 | -0.024 [-0.053; +0.004] | 11.7 | +0.0032 [+0.0019; +0.0045] | 0.9701 |
| all leagues, 2024/25 | 3907 | early odds alone | 1.647 | -0.034 [-0.072; +0.004] | 11.7 | +0.0082 [+0.0054; +0.0110] | 0.9651 |
| all leagues, 2024/25 | 3907 | closing odds alone | 1.677 | -0.003 [-0.045; +0.041] | 11.9 | +0.0127 [+0.0093; +0.0163] | 0.9606 |
| all leagues, 2025/26 | 3882 | production (early odds) | 1.634 | — | 11.7 | — | 0.9856 |
| all leagues, 2025/26 | 3882 | closing odds | 1.627 | -0.007 [-0.029; +0.014] | 11.7 | +0.0021 [+0.0010; +0.0032] | 0.9836 |
| all leagues, 2025/26 | 3882 | closing odds, model weight 0.3 | 1.657 | +0.023 [-0.005; +0.051] | 11.8 | +0.0056 [+0.0037; +0.0073] | 0.9801 |
| all leagues, 2025/26 | 3882 | Pinnacle closing odds | 1.625 | -0.009 [-0.030; +0.012] | 11.7 | +0.0020 [+0.0009; +0.0031] | 0.9837 |
| all leagues, 2025/26 | 3882 | early odds alone | 1.640 | +0.006 [-0.028; +0.039] | 11.8 | +0.0057 [+0.0033; +0.0082] | 0.9799 |
| all leagues, 2025/26 | 3882 | closing odds alone | 1.657 | +0.023 [-0.015; +0.063] | 11.8 | +0.0087 [+0.0054; +0.0118] | 0.9770 |
| all leagues, 2026/27 | 1608 | production (early odds) | 1.624 | — | 10.0 | — | 0.9602 |
| all leagues, 2026/27 | 1608 | closing odds | 1.609 | -0.015 [-0.049; +0.019] | 9.9 | +0.0029 [+0.0012; +0.0046] | 0.9573 |
| all leagues, 2026/27 | 1608 | closing odds, model weight 0.3 | 1.630 | +0.006 [-0.037; +0.049] | 10.0 | +0.0070 [+0.0042; +0.0098] | 0.9532 |
| all leagues, 2026/27 | 1608 | Pinnacle closing odds | 1.609 | -0.015 [-0.049; +0.019] | 9.9 | +0.0029 [+0.0012; +0.0046] | 0.9573 |
| all leagues, 2026/27 | 1608 | early odds alone | 1.658 | +0.034 [-0.016; +0.085] | 10.5 | +0.0060 [+0.0018; +0.0102] | 0.9542 |
| all leagues, 2026/27 | 1608 | closing odds alone | 1.625 | +0.001 [-0.055; +0.058] | 10.1 | +0.0107 [+0.0053; +0.0160] | 0.9495 |
