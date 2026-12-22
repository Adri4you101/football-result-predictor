# Every goal market in the score matrix (experiment)

Generated with `experiments/fullmarket/compare.py`: BSD odds of every finished match of 2026/27 so far.
Positive log-likelihood difference = gives more probability to the scores that actually happened.

| Group | Matches | Model | Pts/match | Exact % | Δ pts vs 1x2 [95% CI] | Δ exact-score log-lik vs 1x2 [95% CI] |
|---|---|---|---|---|---|---|
| all | 932 | 1x2 | 1.630 | 8.8% | — | — |
| all | 932 | 1x2+ou25 | 1.690 | 10.9% | +0.060 [-0.019; +0.142] | +0.0769 [+0.0503; +0.1028] |
| all | 932 | full | 1.707 | 11.2% | +0.077 [+0.005; +0.149] | +0.0781 [+0.0514; +0.1036] |
| Premier League | 160 | 1x2 | 1.350 | 5.6% | — | — |
| Premier League | 160 | 1x2+ou25 | 1.425 | 8.1% | +0.075 [-0.131; +0.281] | +0.0435 [-0.0044; +0.0891] |
| Premier League | 160 | full | 1.481 | 8.8% | +0.131 [-0.019; +0.306] | +0.0422 [-0.0050; +0.0883] |
| LaLiga | 172 | 1x2 | 1.698 | 9.9% | — | — |
| LaLiga | 172 | 1x2+ou25 | 1.936 | 15.7% | +0.238 [+0.052; +0.442] | +0.0790 [+0.0279; +0.1319] |
| LaLiga | 172 | full | 1.919 | 15.7% | +0.221 [+0.052; +0.395] | +0.0783 [+0.0276; +0.1306] |
| Serie A | 160 | 1x2 | 1.663 | 9.4% | — | — |
| Serie A | 160 | 1x2+ou25 | 1.681 | 10.6% | +0.019 [-0.156; +0.194] | +0.0887 [+0.0267; +0.1534] |
| Serie A | 160 | full | 1.725 | 10.6% | +0.062 [-0.069; +0.194] | +0.0913 [+0.0291; +0.1565] |
| Bundesliga | 126 | 1x2 | 1.627 | 8.7% | — | — |
| Bundesliga | 126 | 1x2+ou25 | 1.706 | 11.9% | +0.079 [-0.159; +0.317] | +0.1274 [+0.0375; +0.2189] |
| Bundesliga | 126 | full | 1.706 | 11.9% | +0.079 [-0.159; +0.317] | +0.1270 [+0.0362; +0.2196] |
| Ligue 1 | 126 | 1x2 | 1.563 | 7.1% | — | — |
| Ligue 1 | 126 | 1x2+ou25 | 1.611 | 10.3% | +0.048 [-0.175; +0.270] | +0.0494 [-0.0101; +0.1082] |
| Ligue 1 | 126 | full | 1.579 | 9.5% | +0.016 [-0.198; +0.222] | +0.0513 [-0.0080; +0.1089] |
| Champions League | 188 | 1x2 | 1.824 | 11.2% | — | — |
| Champions League | 188 | 1x2+ou25 | 1.739 | 9.0% | -0.085 [-0.271; +0.096] | +0.0781 [+0.0138; +0.1470] |
| Champions League | 188 | full | 1.777 | 10.1% | -0.048 [-0.218; +0.117] | +0.0826 [+0.0186; +0.1518] |

## Conclusion
The goal markets help against a matrix built from the 1X2 alone (exact-score log-likelihood +0.078, CI [+0.051;
+0.104]), but almost all of it comes from over/under 2.5: adding over/under 1.5 and 3.5 and both-teams-to-score adds
+0.001 more. And "1X2 + over/under 2.5" was already level with production on 8,290 matches
(`docs/research/OVER_UNDER.md`), because production's Dixon-Coles team rates carry the same goal information.
So production stays. The 1x2 baseline here is weaker than production (no team rates), which is why it trails.
