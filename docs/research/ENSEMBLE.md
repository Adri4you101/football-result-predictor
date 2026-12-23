# Everything at once: odds + Dixon-Coles + recent form + xG + Elo

Generated with `experiments/ensemble/compare.py`. Each source gives a score matrix per match from earlier matches only; the mix is a weighted average whose weights are chosen on **2025/26** by exact-score likelihood and measured once on **2026/27** against production (paired 95% bootstrap CI).

Sources: **odds** (production: 1X2 + over/under 2.5), **dc** (Dixon-Coles on goals, ξ 0.0019/day), **recent** (Dixon-Coles with ×0.9 per week decay: current form), **xg** (Dixon-Coles on BSD's xG, LaLiga only), **elo** (own Elo, `ELO.md`).

## LaLiga: 2026/27, 172 matches (weights chosen on 380 matches of 2025/26)

Weights chosen, everything: **odds** 100%, **dc** 0%, **recent** 0%, **xg** 0%, **elo** 0%

Weights chosen, without the odds: dc 0%, recent 0%, xg 61%, elo 39%

| Strategy | Pts/match | Δ pts vs production | Exact-score log-lik | Δ log-lik | 1X2 log-loss | Exact hits | Most common picks |
|---|---|---|---|---|---|---|---|
| **Production (odds)** | 1.977 | – | -2.9645 | – | 0.9199 | 15.7% | 1-0 31%, 2-1 19%, 1-2 13%, 1-1 11% |
| dc alone | 1.581 | -0.395 [-0.610; -0.192] | -3.0195 | -0.0549 [-0.0960; -0.0138] | 0.9492 | 9.9% | 1-0 42%, 2-1 18%, 1-2 13%, 0-1 13% |
| recent alone | 1.436 | -0.541 [-0.814; -0.273] | -3.0800 | -0.1155 [-0.1737; -0.0584] | 0.9840 | 7.0% | 2-1 27%, 1-0 24%, 1-2 15%, 1-1 13% |
| xg alone | 1.593 | -0.384 [-0.651; -0.122] | -3.0391 | -0.0746 [-0.1202; -0.0289] | 0.9638 | 8.7% | 1-0 53%, 0-1 17%, 2-1 16%, 1-2 10% |
| elo alone | 1.541 | -0.436 [-0.715; -0.163] | -3.0288 | -0.0642 [-0.1102; -0.0182] | 0.9585 | 9.9% | 1-0 51%, 2-1 19%, 2-0 8%, 0-1 7% |
| Mix without the odds | 1.610 | -0.366 [-0.663; -0.076] | -3.0252 | -0.0606 [-0.1033; -0.0193] | 0.9565 | 9.3% | 1-0 57%, 2-1 16%, 0-1 11%, 1-2 8% |
| **Mix of everything** | 1.977 | +0.000 [+0.000; +0.000] | -2.9645 | -0.0000 [-0.0000; +0.0000] | 0.9199 | 15.7% | 1-0 31%, 2-1 19%, 1-2 13%, 1-1 11% |

Same sources on 2025/26 (where the weights were chosen), pts/match: odds 1.789, dc 1.782, recent 1.642, xg 1.718, elo 1.861

## Premier: 2026/27, 160 matches (weights chosen on 380 matches of 2025/26)

Weights chosen, everything: **odds** 95%, **dc** 0%, **recent** 0%, **elo** 5%

Weights chosen, without the odds: dc 21%, recent 0%, elo 79%

| Strategy | Pts/match | Δ pts vs production | Exact-score log-lik | Δ log-lik | 1X2 log-loss | Exact hits | Most common picks |
|---|---|---|---|---|---|---|---|
| **Production (odds)** | 1.375 | – | -2.9830 | – | 1.0314 | 8.1% | 2-1 40%, 1-2 23%, 1-0 15%, 0-1 9% |
| dc alone | 1.587 | +0.212 [-0.075; +0.506] | -2.9720 | +0.0111 [-0.0312; +0.0544] | 1.0141 | 10.6% | 2-1 29%, 1-0 28%, 1-2 14%, 0-1 12% |
| recent alone | 1.375 | +0.000 [-0.281; +0.287] | -3.0385 | -0.0555 [-0.1185; +0.0077] | 1.0563 | 8.8% | 1-0 36%, 2-1 25%, 0-1 12%, 1-1 9% |
| elo alone | 1.581 | +0.206 [-0.075; +0.494] | -2.9657 | +0.0173 [-0.0261; +0.0620] | 1.0078 | 12.5% | 1-0 33%, 1-1 26%, 2-1 24%, 0-1 7% |
| Mix without the odds | 1.556 | +0.181 [-0.100; +0.475] | -2.9653 | +0.0178 [-0.0240; +0.0587] | 1.0074 | 11.9% | 1-0 31%, 1-1 25%, 2-1 25%, 0-1 8% |
| **Mix of everything** | 1.394 | +0.019 [-0.094; +0.131] | -2.9804 | +0.0027 [+0.0003; +0.0053] | 1.0291 | 8.8% | 2-1 39%, 1-2 22%, 1-0 17%, 0-1 9% |

Same sources on 2025/26 (where the weights were chosen), pts/match: odds 1.529, dc 1.482, recent 1.368, elo 1.418

## Conclusion

**The mix of everything is the odds.** Chosen on 2025/26, the weights give the odds 100% in LaLiga and 95% in the
Premier League (Elo 5%); Dixon-Coles, recent form and xG get 0%. Measured on 2026/27 the mix is identical to
production in LaLiga and within noise in the Premier League (+0.019 pts/match [−0.094; +0.131]).

Without the odds, the team models do combine (LaLiga: xG 61% + Elo 39%), but that mix is still 0.37 pts/match
below the odds in LaLiga [−0.66; −0.08]: every source the odds would be mixed with is already inside them.

The Premier League's 2026/27 is the one place where the team models scored more than the odds (+0.21 pts/match,
160 matches, CI crosses 0); in 2025/26 it was the other way round (odds 1.529, Dixon-Coles 1.482, Elo 1.418): noise,
not a reason to switch. Re-measure at the end of the season.
