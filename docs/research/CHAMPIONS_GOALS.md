# Are goals missing in the Champions League league phase? (2026-12-08)

Adrián's question: in the league phase matches open up and there are more goals; does the model fall short?
Data: 378 league-phase matches since 2024/25, weekly walk-forward (each week the model only sees the past).
Scripts: `experiments/blowouts/totals.py` and `experiments/blowouts/champions.py`.

## Results
| | Predicted | Actual |
|---|---|---|
| Goals per match | 3.33 | 3.43 |
| Over 2.5 | 64% | 66% |
| Over 3.5 | 41% | **47%** |
| 1 goal or fewer | 17% | 19% |
| Both teams score | 57% | 54% |
| Difference ≥ 3 | 23% | **28%** |
| Goals of the **recommended** score | 2.52 | 3.43 |

In 2026/27 the gap is larger (3.54 → 3.76 goals; over 3.5: 46% → 54%), with only 90 matches.

- The model **already knows** there are more goals in the Champions League: it predicts 3.3–3.5 per match thanks to the
  per-competition level. On average it falls 3% short (6% this season).
- What fails are the **tails**: there are more 4+ goal matches and more thrashings than predicted, and at the same time
  slightly more 0–1 goal matches. Results are more spread out than in a Poisson, and a single factor doesn't fix it.
- The goal factor that best explains the scores is ×1.025–×1.05. Chosen with earlier seasons and measured
  on the next one: 25/26 +0.000 pts; 26/27 +0.033 pts (95% CI [0.000; +0.100]). It's a small improvement and can't be
  told apart from noise.
- The recommended score adds up to 2.5 goals and not 3.4 **because of Kicktipp's rules**: the most frequent actual
  results are still short (1-0 9.3%, 2-0 6.9%, 2-1 6.6%). Adding a goal to the recommended score lowers the points:
  +1 to the winner (2-1 → 3-1) gives 1.65 pts/match and +1 to each (2-1 → 3-2) gives 1.64, against 1.74.
- Separating favourite and underdog further calibrates the thrashings (28.8% against 28.3% actual), but the points
  don't change (1.746 against 1.743).

## Decision
No changes to the model for now: no correction improves out-of-sample points beyond noise.
Repeat at the end of the season with the full 2026/27, when there are more high-scoring matches. If ×1.025–1.05
holds, raise the Champions League goal level by that factor.
