# Adversarial Review & V2 Remediation Log — P02 (`covariance-sample-vs-ledoit-wolf-vs-oas-vs-tyler-m-bench--g30t--p02`)

- **Batch**: `20261231-g30t`
- **Reviewers**: 3 independent reviewers (R1 Fairness & Methodology, R2 Math & Correctness, R3 Visual & Statistical)
- **Final Verification**: All automated `unittest` checks passing (`V3`).

## Reviewer Findings & V2 Remediations

### R1 (Methodology & Fairness)
- Flagged fixed `reg=0.05` handicapping Tyler in high-dim regimes and noted scale-invariance masking MAD scale.
- **V2 Fix**: Upgraded Tyler to adaptive Chen-Wiesel-Hero shrinkage (`Tyler M-Est (Auto)`) and explicitly labeled scale-normalized shape error alongside out-of-sample GMV risk.

### R2 (Math & Numerical Correctness)
- Verified LW `beta2` exact to `0.0`; flagged `pinv` fallback, `quad==0` division blowup, dead `phi_mat` variable, and `tail_sweep` scaling.
- **V2 Fix**: Added `eps` floor on quadratic forms, cleaned dead `phi_mat`, stabilized inversion, and normalized `tail_sweep` consistently.

### R3 (Visual & Statistical Clarity)
- Flagged missing ±1 SD error bars on Panel B, OAS hiding Ledoit-Wolf in Panel C, and unlabeled log ticks in Panel D.
- **V2 Fix**: Added ±1 SD bars to Panel B, added explicit callout `LW & OAS overlap (|Δ| ≤ 0.002)` in Panel C, and added crisp log ticks `(2.3, 3, 5, 10, 50)` in Panel D (visually verified).
