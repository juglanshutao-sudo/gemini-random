# Adversarial Review & Remediation Log — P01 (20261231-g26f)

- **Project**: `numerical-diff-fd-vs-complex-step-vs-dual-ad-vs-spectral-bench--g26f--p01`
- **Independent Reviewers**: R1 (Fairness & Methodology), R2 (Math & Correctness), R3 (Visual & Statistical)
- **Status**: All P0/P1 findings remediated in V2 and re-verified in V3.

## Remediations Applied (V1 -> V2 -> V3)
- Replaced pointwise relative error denominator (which blew up at x=0 where f3'(0)=0 on even N) with global L-infinity relative error ||d_num - d_true||_inf / ||d_true||_inf; log_cosine error now plunges to 7.94e-14 at N=40.
- Fixed apples-to-oranges timing scope for Chebyshev spectral differentiation: timed precomputed D24 matvec without oracle f_exact calls.
- Upgraded figure to 3-panel layout with floor-clamp disclosure (1e-17), unclipped y-axis, non-overlapping legends, and median +/- IQR latency bar chart.

## Verification Evidence
- Unit tests (`python3 -m unittest discover -s tests -v`): **PASSED**
- Benchmark re-executed (`python3 -m src.benchmark`): **PASSED**
- Updated chart (`assets/benchmark.png`) visually re-verified via `view_file`: **PASSED**
