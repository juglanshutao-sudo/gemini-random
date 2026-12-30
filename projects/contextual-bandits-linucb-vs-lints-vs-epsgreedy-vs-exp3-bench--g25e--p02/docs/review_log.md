# Independent Adversarial Review & V2 Remediation Log — P02 (Contextual Bandits Benchmark: LinUCB vs Discounted-LinUCB vs Cholesky LinTS vs EXP3)

- **Batch**: `20261231-g25e`
- **Stage**: `V3` (Post-remediation verified)
- **Independent Reviewers**: R1 (Fairness & Methodology), R2 (Math & Correctness), R3 (Visual & Stats)

## V2 Remediations Applied & Verified

- Removed reward clipping bias against unclipped oracle means so E[r|x] == true_means exactly.
- Added Discounted-LinUCB (D-LinUCB, gamma=0.985) so a context-aware non-stationary learner cleanly wins the abrupt preference drift regime.
- Replaced per-step multivariate_normal SVD in LinTS with Cholesky sampling and noise-calibrated exploration scale v = max(0.25, 0.65*sigma).
- Expanded from 10 to 20 independent SeedSequence runs with median, IQR, ddof=1 SD, runtime IQR, and annotated drift marker.

## Final Verification
- `python3 -m unittest discover -s tests`: **PASS**
- `assets/benchmark.png`: Visually inspected in V1 and re-verified after V2 fixes via `view_file` (**PASS**).
