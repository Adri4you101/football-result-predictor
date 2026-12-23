# Elo against and inside the current model

Generated with `experiments/elo/compare.py`. Own Elo over every match since July 2023 in date order (each match only sees earlier results); ClubElo's API did not answer (timeout), so it isn't used. K, goal-difference multiplier, the 1X2 logit and the blend weights are chosen on **2025/26** and measured once on **2026/27**. Log-loss = 1X2 (lower is better); points = Kicktipp at 90' (win 2/3/6, draw 3/6). Δ = paired difference with the reference, 95% bootstrap CI.

Chosen on 2025/26: **K = 10**, goal-difference multiplier **yes**.

## LaLiga: 2026/27, 172 matches (172 with odds); selection 2025/26: 380

Elo logit chosen on 2025/26: home advantage 80 pts, draw width 0.59, scale 1.20. Elo weight chosen: 0.7 with Dixon-Coles, 0.2 with production.

| Strategy | Log-loss | Δ log-loss [95% CI] | Pts/match | Δ pts [95% CI] |
|---|---|---|---|---|
| Dixon-Coles alone (no odds) | 0.9492 | reference | 1.581 | reference |
| Elo alone | 0.9585 | +0.0093 [-0.0162; +0.0354] | 1.541 | -0.041 [-0.238; +0.151] |
| Dixon-Coles + Elo (0.7) | 0.9526 | +0.0034 [-0.0150; +0.0211] | 1.547 | -0.035 [-0.209; +0.140] |
| **Production (with odds)** | 0.9199 | reference | 1.977 | reference |
| Production + Elo (0.2) | 0.9246 | +0.0047 [-0.0009; +0.0105] | 1.797 | -0.180 [-0.372; -0.006] |

## Champions: 2026/27, 108 matches (18 with odds); selection 2025/26: 189

Elo logit chosen on 2025/26: home advantage 74 pts, draw width 0.41, scale 0.96. Elo weight chosen: 0.1 with Dixon-Coles, 0.1 with production.

| Strategy | Log-loss | Δ log-loss [95% CI] | Pts/match | Δ pts [95% CI] |
|---|---|---|---|---|
| Dixon-Coles alone (no odds) | 0.9228 | reference | 1.667 | reference |
| Elo alone | 0.9319 | +0.0091 [-0.0330; +0.0487] | 1.694 | +0.028 [-0.130; +0.204] |
| Dixon-Coles + Elo (0.1) | 0.9217 | -0.0012 [-0.0056; +0.0030] | 1.630 | -0.037 [-0.093; +0.000] |
| **Production (with odds)** | 0.9055 | reference | 1.750 | reference |
| Production + Elo (0.1) | 0.9063 | +0.0009 [-0.0031; +0.0045] | 1.713 | -0.037 [-0.093; +0.000] |

Only the 90 matches **without odds** (where production is Dixon-Coles alone): Dixon-Coles + Elo Δ log-loss +0.0012 [-0.0031; +0.0053], Δ pts -0.044 [-0.111; +0.000].

## Copa: 2026/27, 118 matches (16 with odds); selection 2025/26: 136

Elo logit chosen on 2025/26: home advantage -58 pts, draw width 0.53, scale 1.07. Elo weight chosen: 0.1 with Dixon-Coles, 0.1 with production.

| Strategy | Log-loss | Δ log-loss [95% CI] | Pts/match | Δ pts [95% CI] |
|---|---|---|---|---|
| Dixon-Coles alone (no odds) | 0.9616 | reference | 1.653 | reference |
| Elo alone | 1.0102 | +0.0486 [-0.0085; +0.1035] | 1.458 | -0.195 [-0.525; +0.136] |
| Dixon-Coles + Elo (0.1) | 0.9622 | +0.0006 [-0.0055; +0.0063] | 1.653 | +0.000 [+0.000; +0.000] |
| **Production (with odds)** | 0.9552 | reference | 1.669 | reference |
| Production + Elo (0.1) | 0.9565 | +0.0013 [-0.0042; +0.0069] | 1.669 | +0.000 [+0.000; +0.000] |

Only the 102 matches **without odds** (where production is Dixon-Coles alone): Dixon-Coles + Elo Δ log-loss +0.0017 [-0.0049; +0.0080], Δ pts +0.000 [+0.000; +0.000].

## Primera RFEF group 1 (Cacereño): 2026/27, 169 matches; selection 2025/26: 20

Own Elo chosen on 2025/26: K = 15, goal-difference multiplier yes.

| Strategy | Log-loss | Δ log-loss [95% CI] | Bar rule hits (1 unless the away side is a clear favourite) |
|---|---|---|---|
| Dixon-Coles (production) | 1.1047 | reference | 43.2% (margin +0.34 chosen on 2025/26) |
| Elo | 1.1636 | +0.0589 [-0.0143; +0.1376] | 42.6% (margin -0.10 chosen on 2025/26) |
| Dixon-Coles + Elo (0.3) | 1.0972 | -0.0075 [-0.0286; +0.0130] | 43.2% (margin +0.14 chosen on 2025/26) |
| Dixon-Coles + Elo (0.5) | 1.1028 | -0.0018 [-0.0362; +0.0351] | 43.2% (margin +0.00 chosen on 2025/26) |
| Dixon-Coles + Elo (0.7) | 1.1177 | +0.0130 [-0.0328; +0.0641] | 42.6% (margin -0.10 chosen on 2025/26) |
| Always the home side | – | – | 42.6% |

## Conclusion

**Elo is not adopted anywhere.**

- **LaLiga:** production (the odds) is far ahead of any team model (log-loss 0.920 against 0.949 for Dixon-Coles and
  0.959 for Elo). Adding Elo to production makes it worse: −0.18 pts/match [−0.37; −0.01], the only significant
  difference in the whole study.
- **Champions League and Copa:** Elo alone is worse than Dixon-Coles (log-loss +0.009 and +0.049), and the weight
  chosen on 2025/26 is the minimum (0.1), with no gain on 2026/27, also on the matches without odds. The joint
  Dixon-Coles already links leagues through all the matches at once; an Elo that starts in July 2023 learns the
  strength of each league only slowly, through the few European and cup matches.
- **Primera RFEF (Cacereño):** Dixon-Coles + Elo 0.3 has a slightly lower log-loss (−0.0075, CI crosses 0) and the
  bar rule hits the same 43.2%. Careful: 2025/26 only has 20 matches in our data, so K and the weights were chosen on
  very little. Nothing beats "always the home side" by more than one match.

The idea in the pasted recipe (rolling xG + Elo ensemble, "8–12% better") does not hold on our data: xG was measured
on 2026-12-20 (`XG.md`, worse) and Elo here. In every league with odds, the odds already contain what Elo knows.
