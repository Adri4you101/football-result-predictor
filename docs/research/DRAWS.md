# Research: draws

Date: 2026-12-07. Reproducible scripts in `experiments/draws/` (full outputs in `experiments/draws/results/`).
All figures come from weekly temporal validation (each week the model is fitted only with earlier matches).

## Executive summary

- **The model doesn't underestimate draws overall**: in LaLiga 2024/25–2026/27 (901 matches) it predicts 25.5% draws on average (0.5 blend) and 25.0% happen. That it almost never recommends a draw is **Kicktipp arithmetic, not a flaw**: with 2.6–2.9 expected goals per match, 1-0/2-1 to the favourite (2 points for the sign + 1 extra for the difference + exact) pays more than 1-1 except in very even *and* low-scoring matches (total λ ≲ 2.4).
- There are two real but small biases: **0-0 is overestimated (8.6% predicted against 5.4% actual) and 1-1 underestimated (11.5% against 14.8%)**, and the model separates matches too little (in very uneven ones it predicts 16% draws and 6% happen; in even ones it predicts ~27% and ~31% happen).
- **None of the 9 corrections tested reliably improves points out of sample.** Those that rise in 2026/27 (up to +0.24 pts/match) drop in 2024/25; pooling the two seasons not used for choosing (521 matches) the best one stays at +0.06 [−0.11, +0.22], within noise.
- **Recommendation: change neither the model nor the recommendation rule** (`frp/` hasn't been touched). Do add a **"draw risk"** indicator to the website (low / medium / high with the blend's P(X); 11% / 28% / 33% of draws happen) next to the expected points of the best draw, so Adrián can decide in even matches.
- For Adrián: his LaLiga draws work (15 draws, 2.20 pts per draw against an average of 1.74; he picks them in matches with a mean P(X) of 29%). In the Champions League the league phase has few draws (12%) and the model overestimates them: there it's better to pick them even less.

## 1. Calibration of P(draw)

### LaLiga, by season (`calibration.py`)

| Season | n | Model | Market | Blend 0.5 | Actual | Actual 0-0 | Actual 1-1 | Actual 2-2 |
|---|---|---|---|---|---|---|---|---|
| 2024/25 | 380 | 25.9% | 26.0% | 25.9% | 25.5% | 5.5% | 15.0% | 4.2% |
| 2025/26 | 380 | 25.0% | 26.0% | 25.5% | 24.5% | 3.9% | 15.3% | 4.2% |
| 2026/27 | 141 | 24.2% | 24.2% | 24.2% | 24.8% | 9.2% | 12.8% | 2.1% |
| Total | 901 | 25.3% | 25.7% | 25.5% | 25.0% | 5.4% | 14.8% | 3.9% |

The mean is right in all three cases (model alone, market alone and blend). The 25% draws figure in 2026/27 is normal: it matches what was predicted (24.2%).

### Specific draws (0.5 blend)

| Season | 0-0 predicted | 0-0 actual | 1-1 predicted | 1-1 actual | 2-2 predicted | 2-2 actual |
|---|---|---|---|---|---|---|
| 2024/25 | 9.2% | 5.5% | 11.7% | 15.0% | 4.2% | 4.2% |
| 2025/26 | 8.5% | 3.9% | 11.6% | 15.3% | 4.5% | 4.2% |
| 2026/27 | 7.1% | 9.2% | 11.0% | 12.8% | 4.8% | 2.1% |
| Total | 8.6% | 5.4% | 11.5% | 14.8% | 4.4% | 3.9% |

0-0: z = −3.3; 1-1: z = +3.0. 1-1 happens more than predicted in all three seasons (and in 2023/24, 13.4%). 0-0, on the other hand, varies a lot from year to year (8.2% in 2023/24, 3.9% in 2025/26, 9.2% in 2026/27): a 0-0 correction learnt in one year doesn't work the next.

### By P(X) band (2024/25–2026/27, 901 matches)

| P(X) band | Model: n / predicted / actual | Market: n / predicted / actual | Blend: n / predicted / actual |
|---|---|---|---|
| < 20% | 133 / 16.3% / 6.0% | 141 / 15.5% / 6.4% | 130 / 15.9% / 6.2% |
| 20–23% | 127 / 21.6% / 18.1% | 74 / 21.5% / 20.3% | 95 / 21.6% / 16.8% |
| 23–26% | 222 / 24.7% / 29.7% | 147 / 24.6% / 20.4% | 184 / 24.6% / 25.5% |
| 26–29% | 201 / 27.4% / 31.3% | 263 / 27.7% / 30.4% | 259 / 27.5% / 32.0% |
| 29–32% | 152 / 30.4% / 30.9% | 229 / 30.4% / 32.8% | 182 / 30.4% / 30.8% |
| ≥ 32% | 66 / 33.9% / 27.3% | 47 / 33.1% / 34.0% | 51 / 33.2% / 29.4% |

(Standard error of each cell: ±2–7 percentage points.) Calibration slope (regression of actual draw on P(X)): model 1.42, market 1.68, blend 1.67. Greater than 1 = the real differences between matches are larger than predicted: in uneven ones there are far fewer draws than predicted, in even ones slightly more (~31% against ~27–28%). Above 26% the actual frequency flattens out around 31%: P(X) tells "uneven" apart from "even" well, but doesn't tell even matches apart.

### Dixon-Coles rho

| Season | mean rho | min | max |
|---|---|---|---|
| 2024/25 | −0.044 | −0.125 | 0.042 |
| 2025/26 | −0.004 | −0.041 | 0.029 |
| 2026/27 | −0.016 | −0.045 | 0.013 |

Rho never hits the bound (±0.25) and adds little: with rho = 0 the mean P(X) goes from 25.3% to 24.8%. Rho affects 0-0 and 1-1 in the same direction, so it can't correct the 0-0 too high / 1-1 too low bias.

**Why the model picks fewer draws this season** (11.8% of draw recommendations in 2024/25, 4.5% in 2025/26, 2.8% in 2026/27): rho closer to 0 and more goals (2.94 per match in 2026/27 against 2.6–2.7 before). More expected goals ⇒ lower P(X) and fewer 1-1s.

## 2. Why is a draw almost never recommended? (`arithmetic.py`)

Expected points (EP) of a draw prediction X-X: 3·P(draw) + 3·P(exact X-X). Those of 1-0: 2·P(home win) + 1·P(wins by 1) + 3·P(1-0). The 1-0 collects the sign of every home win and an extra point on every 2-1, 3-2…

Recommendation by total λ and balance (rho = −0.02):

| total λ \ λ home/λ away | 1.00 | 1.10 | 1.20 | 1.35 | 1.50 |
|---|---|---|---|---|---|
| 1.8 | 0-0 (X 33%) | 0-0 (X 33%) | 0-0 (X 33%) | 1-0; 0-0 −0.07 | 1-0; 0-0 −0.17 |
| 2.2 | 1-1 (X 30%) | 1-0; 1-1 −0.05 | 1-0; 1-1 −0.13 | 1-0; 1-1 −0.25 | 1-0; 1-1 −0.35 |
| 2.6 | 0-1; 1-1 −0.02 | 1-0; 1-1 −0.11 | 1-0; 1-1 −0.19 | 1-0; 1-1 −0.31 | 1-0; 1-1 −0.42 |
| 3.0 | 1-2; 1-1 −0.11 | 2-1; 1-1 −0.20 | 2-1; 1-1 −0.28 | 2-1; 1-1 −0.40 | 2-1; 1-1 −0.50 |

("−0.11" = expected points the best draw is short of.) The draw only wins with total λ ≲ 2.4 and near symmetry. In a symmetric match with λ = 1.2 per team (P(X) 28%), 1-1 and 1-0 tie at 1.24 EP; with λ = 1.4 (P(X) 26%) 1-1 already loses (1.14 against 1.19). It takes P(X) ≳ 28–30% *and* few goals.

In real matches (LaLiga 2024/25–2026/27, 0.5 blend): it recommends a draw in 7.3% (1-0 415 times, 0-1 150, 2-1 104, 1-2 84, 2-0 68, 1-1 37, 0-0 29). The best draw is ≤0.05 EP behind in 13.8% of matches and ≤0.10 in 19.4%. For the draw to be the recommendation in half the matches the diagonal would have to be multiplied by 1.3 (mean P(X) of 31%, against the actual 25%).

In the 124 matches where the draw is ≤0.05 EP behind, 33.1% draws happen with 30.6% predicted: slightly underestimated (+2.5 points, within ±4 of error), consistent with the slope > 1. It's the only place where an "extra" draw could pay, but section 3 shows that in practice it doesn't pay reliably.

**Conclusion:** recommending draws rarely is correct under these rules. Recommending a draw in 25% of matches because 25% happen would be a mistake: the optimal prediction doesn't reproduce frequencies, it maximises points.

## 3. Candidate corrections (`corrections.py`)

`cmd_backtest` protocol: the parameter is chosen in 2025/26 (380 matches) and measured in 2026/27 (141). As a second check, 2024/25 (380) isn't used for choosing either. Δ = points/match difference against the base (0.5 blend) with a paired 95% bootstrap interval. "Score ll" = exact-score log-loss (a proper scoring rule: measures whether the matrix is better calibrated). Corrections that change probabilities are chosen with two criteria: points (like the backtest) and score ll.

Base: 2025/26 1.842 pts; 2026/27 1.787 pts, 56.0% 1X2, 13.5% exact, picks draw 2.8%; 2024/25 1.782 pts.

| Variant [criterion] | Parameter | Pts 25/26 | Pts 26/27 | Δ 26/27 | Δ 24/25 | Δ outside (521) | 1X2 26/27 | Exact 26/27 | Picks draw 26/27 | Score ll outside |
|---|---|---|---|---|---|---|---|---|---|---|
| Base (0.5 blend) | – | 1.842 | 1.787 | – | – | – | 56.0% | 13.5% | 2.8% | 2.8109 |
| Inflate diagonal ×k (diagonal-inflated, D ∝ diagonal) [both] | 1.0 | 1.842 | 1.787 | 0 | 0 | 0 | 56.0% | 13.5% | 2.8% | 2.8109 |
| Inflate 0-0 and 1-1 (k00, k11) [points] | (0.9; 1.3) | 1.871 | 2.028 | +0.241 [−0.07, +0.58] | −0.013 [−0.20, +0.18] | +0.056 [−0.11, +0.22] | 58.2% | 17.7% | 26.2% | 2.8055 |
| Inflate 0-0 and 1-1 (k00, k11) [score ll] | (0.6; 1.3) | 1.845 | 1.950 | +0.163 [−0.06, +0.39] | −0.055 [−0.21, +0.09] | +0.004 [−0.12, +0.13] | 58.9% | 15.6% | 13.5% | 2.8064 |
| Inflate only 1-1 ×k11 [points] | 1.1 | 1.861 | 1.823 | +0.035 [−0.15, +0.23] | −0.074 [−0.20, +0.05] | −0.044 [−0.15, +0.06] | 56.7% | 13.5% | 10.6% | 2.8086 |
| Inflate only 1-1 ×k11 [score ll] | 1.4 | 1.821 | 1.887 | +0.099 [−0.30, +0.52] | −0.050 [−0.28, +0.17] | −0.010 [−0.21, +0.19] | 53.2% | 17.0% | 41.8% | 2.8074 |
| Move mass from 0-0 to 1-1 (same P(X)) [points] | 0 | 1.842 | 1.787 | 0 | 0 | 0 | 56.0% | 13.5% | 2.8% | 2.8109 |
| Move mass from 0-0 to 1-1 (same P(X)) [score ll] | 0.5 | 1.800 | 1.901 | +0.113 [−0.13, +0.37] | −0.053 [−0.23, +0.12] | −0.008 [−0.15, +0.13] | 57.4% | 14.9% | 16.3% | 2.8108 |
| Fixed rho [points] | 0.05 | 1.813 | 1.702 | −0.085 [−0.21, +0.02] | +0.053 [−0.09, +0.20] | +0.015 [−0.09, +0.13] | 54.6% | 12.1% | 0.7% | 2.8098 |
| Fixed rho [score ll] | 0.0 | 1.795 | 1.745 | −0.043 [−0.11, +0.00] | −0.018 [−0.12, +0.08] | −0.025 [−0.10, +0.05] | 55.3% | 12.8% | 2.1% | 2.8096 |
| Bivariate Poisson λ3 = c·min(λ) [both] | 0.05 | 1.816 | 1.681 | −0.106 [−0.21, −0.02] | −0.026 [−0.13, +0.07] | −0.048 [−0.13, +0.03] | 54.6% | 11.3% | 2.8% | 2.8073 |
| P(X) from the odds (rest, 0.5 blend) [points] | X weight 0.0 | 1.845 | 1.837 | +0.050 [−0.13, +0.22] | +0.005 [−0.12, +0.13] | +0.017 [−0.08, +0.12] | 58.2% | 12.8% | 10.6% | 2.8063 |
| P(X) with its own weight [score ll] | X weight 0.75 | 1.839 | 1.723 | −0.064 [−0.17, +0.00] | −0.039 [−0.12, +0.02] | −0.046 [−0.10, +0.01] | 54.6% | 12.8% | 1.4% | 2.8136 |
| Recalibrate P(X) (logistic a, b) [points] | (0.2; 1.0) | 1.866 | 1.922 | +0.135 [−0.26, +0.53] | −0.058 [−0.28, +0.16] | −0.006 [−0.20, +0.18] | 57.4% | 14.9% | 36.2% | 2.8150 |
| Recalibrate P(X) (logistic a, b) [score ll] | (−0.1; 2.0) | 1.800 | 1.709 | −0.078 [−0.30, +0.14] | −0.063 [−0.24, +0.11] | −0.067 [−0.21, +0.08] | 53.9% | 12.1% | 12.1% | 2.8056 |
| Threshold: draw if P(X) ≥ t [points] | 0.33 | 1.850 | 1.787 | 0 | −0.029 [−0.09, +0.02] | −0.021 [−0.06, +0.01] | 56.0% | 13.5% | 2.8% | 2.8109 |
| Bonus: draw if it's ≤ δ EP behind [points] | 0.08 | 1.845 | 1.801 | +0.014 [−0.16, +0.19] | −0.058 [−0.20, +0.08] | −0.038 [−0.15, +0.08] | 56.7% | 12.8% | 10.6% | 2.8109 |

What we see:

- **No out-of-sample Δ (521 matches) differs from 0**: every interval crosses zero. The only one with its whole interval below 0 in 2026/27 is the bivariate Poisson (−0.11).
- Selection in 2025/26 by points is very noisy: neighbouring parameters change 0.05–0.09 pts/match (e.g. inflate diagonal: 1.842 / 1.818 / 1.797 / 1.792 / 1.834 with k = 1.0 / 1.05 / 1.10 / 1.15 / 1.20). What comes out "best" in 2025/26 is largely luck.
- **Those that shine in 2026/27 (k00/k11, recalibration, moving mass to 1-1) lose in 2024/25.** 2026/27 has many 0-0s (9.2%) and, with 141 matches, a couple of extra 1-1s moves 0.1 pts/match.
- Inflating the whole diagonal worsens the log-loss in every case and in 2025/26 never beats the base: confirms that total P(X) isn't underestimated.
- The **calibration** corrections do slightly improve the out-of-sample score ll (recalibrating with b = 2: 2.8056 against 2.8109; k00 = 0.9/k11 = 1.3: 2.8055; P(X) from the odds: 2.8063), but they don't translate into points. Using the market's P(X) improves the 1X2 log-loss in 2026/27 (0.935 against 0.944) and barely changes the points (+0.017 [−0.08, +0.12] over 521 matches); with the log-loss criterion in 2025/26, on the other hand, almost the model's one is chosen (weight 0.75). Inconsistent result: not worth it.
- Free/per-season rho: rho is already free (never hits the bound) and is refitted every week. Fixing it to any value gains nothing.
- Not tested: a Karlis-Ntzoufras zero-inflated/diagonal-inflated model fitted by maximum likelihood inside Dixon-Coles (with its own distribution D on the diagonal). The "inflate diagonal" (D ∝ current diagonal) and "k00, k11" (free D on 0-0 and 1-1) variants cover its two useful cases as post-processing; neither gives points.

## 4. Impact on Adrián's predictions (`user.py`, aggregates only)

229 of his 238 predictions matched with the website's prediction (0.5 blend; Champions League with the joint model, after extra time and penalties); the remaining 9 don't match (match not found or different result).

**LaLiga (139 matches, 242 points, 1.74/match).** Actual draws 35 (25%). Adrián picks a draw 15 times (11%), gets 6 right and scores 33 points with them (2.20 per draw). The model picks a draw 4 times. In the matches where Adrián picks a draw the model's mean P(X) is 29% (overall mean 24%): he already chooses well where.

| Rule applied to his predictions | Changes | Points | Δ |
|---|---|---|---|
| If the model recommends a draw, pick its draw | 4 | 248 | +6 |
| High risk (P(X) ≥ 28%) → best draw | 17 | 242 | 0 |
| High risk and the best draw ≤ 0.08 EP behind → draw | 5 | 246 | +4 |
| Best draw ≤ 0.08 EP behind → draw (bonus) | 13 | 255 | +13 |
| His draws with low risk (< 23%) → the model's score | 0 | 242 | 0 |
| All his draws → the model's score | 15 | 238 | −4 |
| Always follow the model | 110 | 244 | +2 |

**Champions League (90 matches, league phase, 173 points, 1.92/match).** Actual draws 11 (12%). Adrián picks a draw 6 times (7%), gets 2 right and scores 6 points (1.00 per draw). The model picks none and there's never high risk.

| Rule | Changes | Points | Δ |
|---|---|---|---|
| The model's draw rules (all of the above) | 0 | 173 | 0 |
| His draws with low risk (< 23%) → the model's score | 3 | 170 | −3 |
| All his draws → the model's score | 6 | 167 | −6 |
| Always follow the model | 72 | 165 | −8 |

Honest reading: these are very few changes. The bonus rule (+13 in LaLiga) changes 13 predictions: it wins in 7, loses in 5; on the 521-match backtest that same rule gives −0.04 pts/match. There's no basis to recommend it. His LaLiga draws have gone well (2.20 per draw, 40% right with ~29% expected: some luck, but he picks them in the right matches). In the Champions League his draws pay little, as expected with 12% draws in the league phase.

## 5. Champions League and Copa at 90' (`calibration.py`, `champions.py`)

Joint model, model only (ESPN doesn't keep past odds).

| Competition | n | Predicted P(X) | Actual draws at 90' |
|---|---|---|---|
| Champions League, league phase 2024/25 | 144 | 21.6% | 12.5% |
| Champions League, league phase 2025/26 | 144 | 19.9% | 17.4% |
| Champions League, league phase 2026/27 | 90 | 18.8% | 12.2% |
| **Champions League, league phase, total** | 378 | 20.3% | 14.3% (z ≈ −2.9) |
| Champions League, knockouts (at 90') | 90 | 21.2% | 20.0% |
| Copa from the round of 16 (at 90') | 34 | 20.6% | 17.6% |

In the Champions League league phase the model **overestimates** draws (and falls short on goals: 3.27 predicted against 3.43 actual). Deflating the diagonal ×0.8 (chosen in 2025/26) improves the out-of-sample 1X2 log-loss (2026/27: 0.829 → 0.818; 2024/25: 0.939 → 0.923) but **doesn't change a single prediction in 2026/27** (the model no longer picks draws in the Champions League: 0–1.4%) and in 2024/25 gives +0.014 pts/match. It only improves the % shown. Knockouts and Copa: well calibrated (small samples).

## Recommendation

1. **Change neither the model nor the maximum-expected-points rule.** No draw correction gives an out-of-sample improvement distinguishable from noise (the best: +0.06 [−0.11, +0.22] pts/match over 521 matches, and it loses in 2024/25). `frp/` hasn't been touched.
2. **"Draw risk" indicator on the website** (doesn't change the recommendation, helps decide). With the blend's P(X):

   | Level | P(X) | % of matches | Actual draws (2024/25–2026/27) |
   |---|---|---|---|
   | Low | < 23% | 25% | 10.7% |
   | Medium | 23–28% | 41% | 27.5% |
   | High | ≥ 28% | 34% | 32.5% |

   And next to it: "1-1 would give X expected points (−Y against the recommended pick)". When Y ≤ 0.05 (14% of matches) picking a draw makes practically no difference: there Adrián can decide on gut feeling without losing anything in expectation. Careful not to apply the levels to the Champions League without recalibrating: there P(X) is inflated.
3. **Optional, cosmetic only:** in the Champions League league phase multiply draws by 0.8 so the % are more realistic. Doesn't change points; left pending.
4. **Look again** when there's another season (full 2026/27): the 1-1 up / 0-0 down bias is statistically clear (z ≈ ±3), and if it holds, a k00/k11-type correction chosen with two seasons could start to pay. Today there's no evidence.

## How to reproduce

```bash
.venv/bin/python experiments/draws/common.py          # builds the predictions cache (≈2 s)
.venv/bin/python experiments/draws/calibration.py     # 1, 5 and risk levels
.venv/bin/python experiments/draws/arithmetic.py      # 2
.venv/bin/python experiments/draws/corrections.py     # 3
.venv/bin/python experiments/draws/champions.py       # 5 (Champions League league phase)
.venv/bin/python experiments/draws/user.py /path/to/my_predictions.csv   # 4 (private data, not versioned)
```
