# Every goal market in the score matrix (experiment)

Generated with `experiments/fullmarket/compare.py` on 2026-12-23: BSD odds of every finished match of 2026/27
so far. The reference is production (1x2+ou25, since 2026-12-22).
Positive log-likelihood difference = gives more probability to the scores that actually happened.

| Group | Matches | Model | Pts/match | Exact % | Δ pts vs 1x2+ou25 [95% CI] | Δ exact-score log-lik vs 1x2+ou25 [95% CI] |
|---|---|---|---|---|---|---|
| all | 932 | 1x2 | 1.630 | 8.8% | -0.060 [-0.142; +0.019] | -0.0769 [-0.1028; -0.0503] |
| all | 932 | 1x2+ou25 | 1.690 | 10.9% | — | — |
| all | 932 | 1x2+ou | 1.701 | 10.8% | +0.011 [-0.026; +0.047] | -0.0003 [-0.0020; +0.0014] |
| all | 932 | 1x2+ou25+btts | 1.708 | 11.1% | +0.018 [-0.010; +0.045] | +0.0018 [+0.0002; +0.0034] |
| all | 932 | full | 1.707 | 11.2% | +0.017 [-0.020; +0.054] | +0.0012 [-0.0007; +0.0032] |
| all | 932 | full+draw | 1.639 | 9.3% | -0.050 [-0.121; +0.024] | -0.0098 [-0.0225; +0.0028] |
| Premier League | 160 | 1x2 | 1.350 | 5.6% | -0.075 [-0.281; +0.131] | -0.0435 [-0.0891; +0.0044] |
| Premier League | 160 | 1x2+ou25 | 1.425 | 8.1% | — | — |
| Premier League | 160 | 1x2+ou | 1.481 | 8.1% | +0.056 [-0.037; +0.169] | -0.0016 [-0.0048; +0.0018] |
| Premier League | 160 | 1x2+ou25+btts | 1.462 | 8.1% | +0.037 [+0.000; +0.094] | +0.0002 [-0.0028; +0.0036] |
| Premier League | 160 | full | 1.481 | 8.8% | +0.056 [-0.038; +0.169] | -0.0013 [-0.0050; +0.0027] |
| Premier League | 160 | full+draw | 1.369 | 5.6% | -0.056 [-0.244; +0.131] | -0.0058 [-0.0362; +0.0245] |
| LaLiga | 172 | 1x2 | 1.698 | 9.9% | -0.238 [-0.442; -0.052] | -0.0790 [-0.1319; -0.0279] |
| LaLiga | 172 | 1x2+ou25 | 1.936 | 15.7% | — | — |
| LaLiga | 172 | 1x2+ou | 1.895 | 15.1% | -0.041 [-0.145; +0.047] | -0.0020 [-0.0060; +0.0021] |
| LaLiga | 172 | 1x2+ou25+btts | 1.959 | 16.3% | +0.023 [-0.099; +0.140] | +0.0005 [-0.0024; +0.0037] |
| LaLiga | 172 | full | 1.919 | 15.7% | -0.017 [-0.128; +0.081] | -0.0007 [-0.0047; +0.0034] |
| LaLiga | 172 | full+draw | 1.709 | 10.5% | -0.227 [-0.430; -0.035] | -0.0215 [-0.0461; +0.0022] |
| Serie A | 160 | 1x2 | 1.663 | 9.4% | -0.019 [-0.194; +0.156] | -0.0887 [-0.1534; -0.0267] |
| Serie A | 160 | 1x2+ou25 | 1.681 | 10.6% | — | — |
| Serie A | 160 | 1x2+ou | 1.719 | 10.6% | +0.037 [-0.087; +0.156] | +0.0019 [-0.0015; +0.0055] |
| Serie A | 160 | 1x2+ou25+btts | 1.719 | 10.6% | +0.037 [+0.000; +0.094] | +0.0018 [-0.0023; +0.0060] |
| Serie A | 160 | full | 1.725 | 10.6% | +0.044 [-0.075; +0.163] | +0.0026 [-0.0013; +0.0068] |
| Serie A | 160 | full+draw | 1.719 | 9.4% | +0.037 [-0.106; +0.181] | -0.0005 [-0.0276; +0.0276] |
| Bundesliga | 126 | 1x2 | 1.627 | 8.7% | -0.079 [-0.317; +0.159] | -0.1274 [-0.2189; -0.0375] |
| Bundesliga | 126 | 1x2+ou25 | 1.706 | 11.9% | — | — |
| Bundesliga | 126 | 1x2+ou | 1.722 | 11.9% | +0.016 [+0.000; +0.048] | -0.0033 [-0.0088; +0.0016] |
| Bundesliga | 126 | 1x2+ou25+btts | 1.706 | 11.9% | +0.000 [+0.000; +0.000] | +0.0026 [-0.0026; +0.0087] |
| Bundesliga | 126 | full | 1.706 | 11.9% | +0.000 [+0.000; +0.000] | -0.0004 [-0.0067; +0.0060] |
| Bundesliga | 126 | full+draw | 1.698 | 11.9% | -0.008 [-0.159; +0.143] | -0.0173 [-0.0598; +0.0226] |
| Ligue 1 | 126 | 1x2 | 1.563 | 7.1% | -0.048 [-0.270; +0.175] | -0.0494 [-0.1082; +0.0101] |
| Ligue 1 | 126 | 1x2+ou25 | 1.611 | 10.3% | — | — |
| Ligue 1 | 126 | 1x2+ou | 1.579 | 9.5% | -0.032 [-0.119; +0.032] | +0.0017 [-0.0029; +0.0065] |
| Ligue 1 | 126 | 1x2+ou25+btts | 1.619 | 10.3% | +0.008 [-0.071; +0.095] | +0.0006 [-0.0022; +0.0036] |
| Ligue 1 | 126 | full | 1.579 | 9.5% | -0.032 [-0.119; +0.032] | +0.0019 [-0.0029; +0.0068] |
| Ligue 1 | 126 | full+draw | 1.500 | 7.1% | -0.111 [-0.333; +0.119] | -0.0175 [-0.0495; +0.0141] |
| Champions League | 188 | 1x2 | 1.824 | 11.2% | +0.085 [-0.096; +0.271] | -0.0781 [-0.1470; -0.0138] |
| Champions League | 188 | 1x2+ou25 | 1.739 | 9.0% | — | — |
| Champions League | 188 | 1x2+ou | 1.761 | 9.6% | +0.021 [-0.048; +0.096] | +0.0014 [-0.0031; +0.0058] |
| Champions League | 188 | 1x2+ou25+btts | 1.739 | 9.0% | +0.000 [+0.000; +0.000] | +0.0045 [+0.0006; +0.0089] |
| Champions League | 188 | full | 1.777 | 10.1% | +0.037 [-0.037; +0.117] | +0.0046 [-0.0008; +0.0101] |
| Champions League | 188 | full+draw | 1.793 | 11.2% | +0.053 [-0.085; +0.197] | -0.0003 [-0.0311; +0.0280] |
## Conclusion (2026-12-23, against production)
Production (1X2 + over/under 2.5) already takes almost everything the goal markets carry:
- over/under 1.5 and 3.5 add nothing (log-lik −0.0003 [−0.0020; +0.0014]);
- both-teams-to-score adds a significant but tiny +0.0018 [+0.0002; +0.0034], about 1/15 of what over/under 2.5
  added over the previous model (+0.028), with points level (+0.018 [−0.010; +0.045]);
- a freer shape (a 4th parameter for draws, fitted to every market) is worse: it follows the margins' noise.
Not adopted: the gain is too small to change the picks and only 932 matches carry these odds (co.uk has no BTTS, so
it can't be checked on the long history). Measure again at the end of the season (`--download` adds new matches).

Update, same day: adopted anyway at Adrián's request, since it is harmless. Measured exactly as production applies it (fit, then the 50/50 blend with the 1X2): log-lik +0.0017 [+0.0001; +0.0032], points −0.001 [−0.030; +0.024], 3.6% of picks change.
