# Adversarial Review & V2 Remediation Log — P01 (`denoise-savgol-vs-butterworth-vs-median-vs-tv1d-bench--g30t--p01`)

- **Batch**: `20261231-g30t`
- **Reviewers**: 3 independent reviewers (R1 Fairness & Methodology, R2 Math & Correctness, R3 Visual & Statistical)
- **Final Verification**: All automated `unittest` checks passing (`V3`).

## Reviewer Findings & V2 Remediations

### R1 (Methodology & Fairness)
- Flagged clipped 5-point hyperparameter grids and L2-vs-L1 mismatch on impulsive spikes.
- **V2 Fix**: Expanded all 4 method grids to 10 points covering wider lambda/cutoff/window ranges and documented the L1 order-statistic vs L2 fidelity distinction.

### R2 (Math & Numerical Correctness)
- Verified Condat TV-1D KKT optimality residual to `3.2e-14`; flagged short-signal (`n < 5`) and NaN/Inf input crashes.
- **V2 Fix**: Added explicit input validation and safe fallback handling for short signals and non-finite values.

### R3 (Visual & Statistical Clarity)
- Flagged Panel C legend overlap with spikes, unannotated spike clipping, and missing Panel D ±1 SD ribbons.
- **V2 Fix**: Repositioned Panel C legend cleanly at top, added explicit `y=±2.5` clipping note (`±3.5–6.0`), and rendered ±1 SD shaded ribbons in Panel D (visually confirmed via V2 PNG inspection).
