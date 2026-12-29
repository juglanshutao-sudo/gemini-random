# Independent Adversarial Review & Remediation — P02 (`quant-rtn-vs-gptq-vs-awq-int4-lab--g7h5--p02`)

- **Reviewer Scope**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Review Status**: Completed in Wave 2; all blocking and major findings remediated in V2 and re-verified in V3.

## Key Remediation Highlights (V1 -> V2 -> V3)
Fixed critical GPTQ Cholesky factor bug (R = cholesky(inv(H)).T so R.T @ R = H^{-1}, verified to <1e-10); added correlated AR(1) & shifted-outlier regimes with N_cal=1024; unified shared log y-axis and labeled +/-1 SD (10 seeds).

## Post-Remediation Verification
- **Automated Tests**: PASS (`tests_passed: true`)
- **Visual Verification**: `verified_via_view_file`
- **Verified Metrics**: 10 seeds (N_cal=1024, d_in=256): correlated_ar1 INT4 GPTQ 0.00373+/-0.00011 (cos=0.9981, 3.09x lower MSE than RTN-Group64 0.01154); correlated_outliers INT4 GPTQ 0.00390 & AWQ 0.00490 vs RTN-Group64 0.01179; INT3 outliers GPTQ 0.02299 & AWQ 0.02657 vs RTN-Group64 0.06261.
