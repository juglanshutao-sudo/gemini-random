# Independent Adversarial Review & V2 Remediation Log

- **Project**: `sqrtm-denman-beavers-vs-newton-schulz-vs-schur-vs-eig-bench--g33w--p01`
- **Batch / Slot**: `20261231-g33w` / `P01`
- **Review Date**: `2026-12-31`
- **Independent Reviewers**: R1 (Methodology & Benchmark Fairness), R2 (Mathematical & Numerical Correctness), R3 (Visual & Statistical Verification)

## V1 -> V2 Remediation Summary

- R1: Added missing EigDecomp baseline (`np.linalg.eigh`/`eig`), moved residual verification outside timed region, added warmup + 3x repetition timing with randomized method order, and added N=16..96 scaling sweep + hostile NearSingular_1e8 & NonNormal_JordanPert regimes.
- R2: Replaced absolute `1e-7` imag cutoff with scale-relative threshold (`1e-10 * max(|X|)`), added overflow-safe Frobenius pre-scaling in Newton-Schulz (`1e200*I` verified), replaced `inv` with `solve` + determinant sign validation in ScaledDB, and flagged nilpotent Jordan blocks as `converged=False`.
- R3: Replaced flat 100% Panel B with N=16..96 scaling + IQR bands, upgraded Panel A & D to dot+IQR plots with labeled `tol=1e-6`/`1e-12` lines, added `iqr_iters` + hatched direct bars in Panel C, and cleared log-x minor tick label overlap.

## Verification Evidence

- Automated unit tests (`python3 -m unittest discover -s tests -v`): **PASS**
- Visual inspection of V1 & V2 `assets/benchmark.png` via image viewer: **PASS**
- Environment note: Remote GitHub push pending due to absent PAT in sandbox (`completed_local_pending_remote_push`).
