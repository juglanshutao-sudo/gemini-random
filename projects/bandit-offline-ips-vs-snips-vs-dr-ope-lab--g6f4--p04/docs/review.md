# Independent Adversarial Review & Remediation — P04 (`bandit-offline-ips-vs-snips-vs-dr-ope-lab--g6f4--p04`)

- **Reviewer Scope**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Review Status**: Completed in Wave 2; all blocking and major findings remediated in V2 and re-verified in V3.

## Key Remediation Highlights (V1 -> V2 -> V3)
Removed asymmetric reward clipping (eliminated -0.01563 z=-8.43 IPS bias); added 2-fold cross-fitted ridge fit_crossfit_qhat; added ESS & max_w diagnostics; expanded to 100 trials (ddof=1); fixed cdf[:,-1]=1.0 and shared y-axis colors.

## Post-Remediation Verification
- **Automated Tests**: PASS (`tests_passed: true`)
- **Visual Verification**: `verified_via_view_file`
- **Verified Metrics**: 100 trials (N=1500): good_overlap_crossfit_biased (ESS=342.9, max_w=45.9) Switch-DR(10) RMSE=0.00699 (bias=-0.00190), DR 0.01143 (bias=+0.00011), SNIPS 0.01413, DM 0.03370, IPS 0.04620; low_overlap_crossfit_clean (ESS=28.6, max_w=236.7) SNIPS 0.05501, DR 0.06471 (bias=+0.00060), Switch-DR(10) 0.09532, DM 0.12346, IPS 0.18814; low_overlap_crossfit_biased (ESS=30.0) DM 0.02721, Switch-DR(10) 0.03985, SNIPS 0.05481, DR 0.06561, IPS 0.19711.
