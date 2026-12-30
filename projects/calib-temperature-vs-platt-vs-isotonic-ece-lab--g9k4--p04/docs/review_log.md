# Review & Remediation Log — P04 (calib-temperature-vs-platt-vs-isotonic-ece-lab--g9k4--p04)

- **Batch**: `20261230-g9k4`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `verified_via_view_file`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Fixed BLOCKER Isotonic-PAVA 0/1 tail NLL blowup with Laplace smoothing (alpha=0.5), flat block endpoints (xmin, xmax), and tied-score aggregation.
- Fixed non-fixed test set in N_cal ablation and upgraded Temperature/Platt fitting to bounded L-BFGS-B on exact log-sum-exp BCE.
- Added adaptive_ece and empty-array guards; visually verified V2 calibration chart via view_file.

## Post-Remediation Verification

N_cal=500, N_test=2000 (10 seeds): overconfident_id Uncal ECE=0.1317/NLL=0.6710 -> Temp 0.0358/0.5275, Platt 0.0380/0.5284, Isotonic 0.0529/0.5447; shifted_bias Uncal 0.1667/0.7150 -> Temp 0.1040/0.5577 -> Platt 0.0378/0.5284; nonlinear_skew Isotonic wins ECE 0.0426 (NLL=0.4602 < Uncal 0.4930).
