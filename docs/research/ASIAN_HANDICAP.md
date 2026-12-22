# Asian handicap odds in the prediction (experiment)

Generated with `experiments/asian/compare.py`. LaLiga, Segunda and 10 European co.uk leagues since July 2024, early average odds (Friday), weekly walk-forward Dixon-Coles for production.

## Conclusion

- **The Asian handicap adds nothing over the 1X2 odds**: "AH + O/U" is level with "1X2 + O/U" (exact-score
  log-likelihood +0.0265 vs +0.0277 over production), and blending the model with the AH-derived 1X2 is identical to
  production (+0.000 pts/match). Not adopted.
- Side finding, new because the over/under experiment (`OVER_UNDER.md`) only measured points: the parameter-free
  **"1X2 + O/U" model has a clearly better exact-score log-likelihood than production** (+0.028 [+0.023; +0.033]
  over 9,387 matches, positive in each season: +0.031, +0.020, +0.039; LaLiga +0.026, Premier +0.017), more exact
  scores (12.2% vs 11.5%) and a better 1X2 log-loss. Points: +0.020 [−0.007; +0.046], positive in each season but
  within noise. A candidate to replace production, decided separately.

| Group | Matches | Variant | Pts/match | Δ pts/match vs production [95% CI] | Exact % | Δ exact-score log-lik [95% CI] | 1X2 log-loss |
|---|---|---|---|---|---|---|---|
| all leagues, all seasons | 9387 | production | 1.652 | — | 11.5 | — | 0.9760 |
| all leagues, all seasons | 9387 | 1X2 + O/U | 1.672 | +0.020 [-0.007; +0.046] | 12.2 | +0.0277 [+0.0232; +0.0325] | 0.9692 |
| all leagues, all seasons | 9387 | AH + O/U | 1.672 | +0.020 [-0.005; +0.045] | 12.0 | +0.0265 [+0.0217; +0.0313] | 0.9701 |
| all leagues, all seasons | 9387 | AH + O/U + 1X2 | 1.673 | +0.021 [-0.006; +0.047] | 12.2 | +0.0268 [+0.0221; +0.0316] | 0.9692 |
| all leagues, all seasons | 9387 | production, AH 1X2 | 1.652 | +0.000 [-0.012; +0.012] | 11.5 | +0.0000 [-0.0005; +0.0005] | 0.9760 |
| LaLiga | 907 | production | 1.802 | — | 14.2 | — | 0.9626 |
| LaLiga | 907 | 1X2 + O/U | 1.822 | +0.021 [-0.066; +0.111] | 14.9 | +0.0261 [+0.0128; +0.0394] | 0.9544 |
| LaLiga | 907 | AH + O/U | 1.792 | -0.010 [-0.086; +0.066] | 14.2 | +0.0257 [+0.0123; +0.0393] | 0.9551 |
| LaLiga | 907 | AH + O/U + 1X2 | 1.805 | +0.003 [-0.083; +0.092] | 14.4 | +0.0248 [+0.0110; +0.0386] | 0.9547 |
| LaLiga | 907 | production, AH 1X2 | 1.768 | -0.033 [-0.087; +0.019] | 14.1 | -0.0000 [-0.0013; +0.0012] | 0.9626 |
| Premier League | 900 | production | 1.549 | — | 10.8 | — | 1.0018 |
| Premier League | 900 | 1X2 + O/U | 1.551 | +0.002 [-0.074; +0.086] | 11.1 | +0.0171 [+0.0048; +0.0296] | 1.0026 |
| Premier League | 900 | AH + O/U | 1.522 | -0.027 [-0.097; +0.044] | 10.4 | +0.0104 [-0.0030; +0.0240] | 1.0053 |
| Premier League | 900 | AH + O/U + 1X2 | 1.547 | -0.002 [-0.081; +0.079] | 10.9 | +0.0128 [+0.0001; +0.0257] | 1.0046 |
| Premier League | 900 | production, AH 1X2 | 1.528 | -0.021 [-0.058; +0.012] | 10.4 | -0.0009 [-0.0027; +0.0006] | 1.0027 |
| all leagues, 2024/25 | 3907 | production | 1.680 | — | 11.9 | — | 0.9733 |
| all leagues, 2024/25 | 3907 | 1X2 + O/U | 1.698 | +0.017 [-0.025; +0.061] | 12.9 | +0.0309 [+0.0239; +0.0381] | 0.9651 |
| all leagues, 2024/25 | 3907 | AH + O/U | 1.700 | +0.020 [-0.025; +0.062] | 12.6 | +0.0305 [+0.0233; +0.0379] | 0.9650 |
| all leagues, 2024/25 | 3907 | AH + O/U + 1X2 | 1.698 | +0.017 [-0.025; +0.060] | 13.0 | +0.0305 [+0.0233; +0.0377] | 0.9647 |
| all leagues, 2024/25 | 3907 | production, AH 1X2 | 1.681 | +0.000 [-0.020; +0.020] | 11.9 | +0.0002 [-0.0002; +0.0006] | 0.9731 |
| all leagues, 2025/26 | 3873 | production | 1.635 | — | 11.7 | — | 0.9855 |
| all leagues, 2025/26 | 3873 | 1X2 + O/U | 1.644 | +0.009 [-0.031; +0.049] | 12.0 | +0.0200 [+0.0138; +0.0261] | 0.9797 |
| all leagues, 2025/26 | 3873 | AH + O/U | 1.648 | +0.014 [-0.023; +0.048] | 11.9 | +0.0162 [+0.0091; +0.0231] | 0.9825 |
| all leagues, 2025/26 | 3873 | AH + O/U + 1X2 | 1.643 | +0.009 [-0.032; +0.048] | 12.0 | +0.0180 [+0.0113; +0.0245] | 0.9805 |
| all leagues, 2025/26 | 3873 | production, AH 1X2 | 1.637 | +0.002 [-0.017; +0.021] | 11.7 | -0.0006 [-0.0017; +0.0004] | 0.9861 |
| all leagues, 2026/27 | 1607 | production | 1.625 | — | 10.0 | — | 0.9599 |
| all leagues, 2026/27 | 1607 | 1X2 + O/U | 1.677 | +0.052 [-0.009; +0.116] | 10.7 | +0.0388 [+0.0254; +0.0521] | 0.9540 |
| all leagues, 2026/27 | 1607 | AH + O/U | 1.663 | +0.039 [-0.021; +0.100] | 10.6 | +0.0413 [+0.0277; +0.0548] | 0.9523 |
| all leagues, 2026/27 | 1607 | AH + O/U + 1X2 | 1.684 | +0.059 [-0.002; +0.123] | 10.8 | +0.0390 [+0.0253; +0.0527] | 0.9529 |
| all leagues, 2026/27 | 1607 | production, AH 1X2 | 1.619 | -0.006 [-0.025; +0.013] | 9.8 | +0.0011 [+0.0005; +0.0018] | 0.9588 |
