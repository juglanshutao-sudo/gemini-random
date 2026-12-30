# Review & Remediation Log — P04 (causal-psm-vs-ipw-vs-aipw-doubly-robust-lab--g10p--p04)

- **Batch**: `20261230-g10p`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `verified_via_view_file`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Redesigned propensity_misspecified DGP with skewed exponential X0 + hinge/step propensity so IPW exhibits true persistent bias (-0.649) while AIPW stays consistent (-0.012).
- Added binary T, clip in (0,0.5), finiteness, and shape guards; expanded to 40 seeds and full regime unit-test coverage.
- Adjusted Panel 1 to log scale and Panel 2 ylim(0.8, 6.4) so IPW mean=1.351 renders cleanly; visually verified causal_benchmark.png via view_file.

## Post-Remediation Verification

40 seeds (true_ate=2.0): both_correct AIPW rmse=0.055 < IPW 0.073 < PSM 0.106 < Naive 0.273; outcome_misspecified Naive bias=+1.912 (rmse=1.915) vs PSM 0.197, IPW 0.208, AIPW 0.244 (bias=+0.074); propensity_misspecified AIPW bias=-0.012 (rmse=0.067) vs PSM 0.202, IPW bias=-0.649 (rmse=0.755, 11.3x higher RMSE than AIPW), Naive 1.981; positivity_stress AIPW 0.101 vs PSM 0.219, IPW 0.849, Naive 3.620.
