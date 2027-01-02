# Adversarial Review & V2 Remediation Log — P04 (`eigen-power-vs-inverse-shift-vs-rayleigh-vs-qr-wilkinson-bench--g30t--p04`)

- **Batch**: `20261231-g30t`
- **Reviewers**: 3 independent reviewers (R1 Fairness & Methodology, R2 Math & Correctness, R3 Visual & Statistical)
- **Final Verification**: All automated `unittest` checks passing (`V3`).

## Reviewer Findings & V2 Remediations

### R1 (Methodology & Fairness)
- Flagged single-vs-full spectrum comparison, tolerance mismatch (`1e-11` vs `1e-10`), untracked RQI target misses, and uncached `np.linalg.solve` in Shift-Invert.
- **V2 Fix**: Cached `scipy.linalg.lu_factor` in Shift-Invert, unified `tol=1e-10`, added `target_hit_rate` and `time_ms_per_eig`, and visually hatched full-spectrum QR in Panel D.

### R2 (Math & Numerical Correctness)
- Verified Householder rank-2 update exact; flagged RQI fake `0.0` residual on exact shift, `power_iteration` nullspace `NaN`, and QR symmetry drift.
- **V2 Fix**: Computed true `||Av - λv||_2` on exact-shift exit, added zero-norm vector guard in Power Iter, and enforced symmetric tridiagonal projection in QR.

### R3 (Visual & Statistical Clarity)
- Flagged severe legend overlaps in Panels B & D and unmarked `max_iter=500` caps.
- **V2 Fix**: Raised y-limits cleanly for legends, added `CAP` hatched bars and hollow sweep markers, and added BLAS warmup eliminating the cold-start Panel D error-bar spike (visually verified).
