# Review & Remediation Log — P04 (survival-kaplanmeier-vs-cox-vs-weibull-aft-lab--g12r--p04)

- **Batch**: `20261230-g12r`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `verified_via_view_file`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Fixed BLOCKER Breslow tie-handling bug in fit_cox_ph by grouping distinct descending event times with max-shifted log-sum-exp and analytical gradient; verified exact 3-way tie loss in unit tests.
- Added Bimodal PH regime distinguishing Cox PH from Weibull AFT, implemented Uno's IPCW C-index, and added strict positive-time / binary-event / shape validation guards.
- Added 10-seed Mean ± SD error bars to Panel 2, Oracle DGP ceiling to Panel 1, and held-out JSON-backed Mean ± SD curves to Panel 3; visually verified V2 survival_benchmark.png via view_file.

## Post-Remediation Verification

10 seeds (N=480, held-out test split): on Bimodal PH hazard jump [6,10], semi-parametric Cox PH achieves held-out curve MAE=0.0514 vs parametric Weibull AFT MAE=0.1009 (1.96x better calibration); under Non-PH Crossing Hazards, Uno IPCW C-index drops to 0.604 (vs ~0.75-0.77 under PH).
