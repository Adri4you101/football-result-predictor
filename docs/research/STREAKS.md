# Recent streaks in the model (experiment)

Generated with `experiments/streaks/compare.py`. Idea from Adrián (2026-12-22): a team on a good run should do better than expected. Weekly walk-forward per league, production prediction (Dixon-Coles + average-odds 1X2, 50/50), streak applied as a goal tilt of β (a team in form scores ×e^β and concedes ×e^−β). Leagues: LaLiga + 10 European leagues. Selection: 2024/25, 2025/26 (6876 matches); test: 2026/27 (1415 matches, 159 of them LaLiga).

## Descriptive look (all seasons, before the test)
Win rate against what the odds expected (11,883 matches): 3 wins in a row +0.5% (±2.3%), 5 wins in a row +4.0% (±4.0%), 3 defeats in a row −3.1% (±2.3%), 3 unbeaten +0.5% (±1.2%). The odds already price most of it.

## Result (β chosen on the selection seasons, measured on the test season against β = 0)

| Variant | Chosen β | Matches touched | Δ pts/match, all leagues [95% CI] | Δ pts/match, LaLiga [95% CI] | Δ log-loss |
|---|---|---|---|---|---|
| rules3 | +0.00 | 27% | +0.000 [+0.000; +0.000] | +0.000 [+0.000; +0.000] | +0.0000 |
| rules53 | +0.03 | 18% | -0.005 [-0.023; +0.012] | -0.063 [-0.164; +0.000] | -0.0018 |
| resid | +0.00 | 100% | +0.000 [+0.000; +0.000] | +0.000 [+0.000; +0.000] | +0.0000 |

Production (β = 0): 1.670 pts/match on selection, 1.624 on test (1.748 LaLiga).

## Conclusion
On the selection seasons no streak tilt gives more points than β = 0: for Adrián's idea (3 wins / 3 defeats) and for the over-performance signal the best β is 0, so nothing changes. The data-snooped variant (5 wins / 3 defeats) picks a tiny β that changes almost no pick and is no better on the test season. In the test season a positive β lowers the 1X2 log-loss slightly, but on the selection seasons it raises it: no consistent effect. The odds (half of the prediction) already price recent form. **Not adopted.**

## All β

| Variant | β | Selection pts | Selection log-loss | Test pts | Test log-loss | Test pts LaLiga |
|---|---|---|---|---|---|---|
| rules3 | -0.10 | 1.652 | 0.9758 | 1.606 | 0.9671 | 1.767 |
| rules3 | -0.05 | 1.657 | 0.9734 | 1.618 | 0.9602 | 1.748 |
| rules3 | +0.00 | 1.670 | 0.9724 | 1.624 | 0.9550 | 1.748 |
| rules3 | +0.03 | 1.666 | 0.9724 | 1.608 | 0.9527 | 1.686 |
| rules3 | +0.06 | 1.662 | 0.9729 | 1.608 | 0.9509 | 1.686 |
| rules3 | +0.10 | 1.648 | 0.9743 | 1.628 | 0.9495 | 1.730 |
| rules3 | +0.15 | 1.637 | 0.9773 | 1.605 | 0.9492 | 1.667 |
| rules53 | -0.10 | 1.663 | 0.9755 | 1.588 | 0.9640 | 1.717 |
| rules53 | -0.05 | 1.664 | 0.9735 | 1.618 | 0.9589 | 1.748 |
| rules53 | +0.00 | 1.670 | 0.9724 | 1.624 | 0.9550 | 1.748 |
| rules53 | +0.03 | 1.672 | 0.9721 | 1.619 | 0.9532 | 1.686 |
| rules53 | +0.06 | 1.663 | 0.9721 | 1.625 | 0.9517 | 1.686 |
| rules53 | +0.10 | 1.655 | 0.9726 | 1.645 | 0.9504 | 1.730 |
| rules53 | +0.15 | 1.646 | 0.9739 | 1.643 | 0.9498 | 1.660 |
| resid | -0.10 | 1.663 | 0.9758 | 1.620 | 0.9643 | 1.711 |
| resid | -0.05 | 1.655 | 0.9728 | 1.637 | 0.9580 | 1.818 |
| resid | +0.00 | 1.670 | 0.9724 | 1.624 | 0.9550 | 1.748 |
| resid | +0.03 | 1.667 | 0.9734 | 1.619 | 0.9547 | 1.616 |
| resid | +0.06 | 1.633 | 0.9754 | 1.591 | 0.9556 | 1.616 |
| resid | +0.10 | 1.610 | 0.9795 | 1.602 | 0.9587 | 1.604 |
| resid | +0.15 | 1.576 | 0.9869 | 1.595 | 0.9654 | 1.509 |
