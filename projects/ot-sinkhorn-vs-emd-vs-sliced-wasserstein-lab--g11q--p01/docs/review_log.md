# Review & Remediation Log — P01 (ot-sinkhorn-vs-emd-vs-sliced-wasserstein-lab--g11q--p01)

- **Batch**: `20261230-g11q`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `verified_via_view_file`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Added debiased sinkhorn_divergence_log and shared _validate_marginals validation in sinkhorn_log.
- Separated Exact EMD (Assignment, uniform) from general Exact EMD (HiGHS LP, N<=80) and added non-uniform rectangular marginal tests.
- Added warmup, 7 seeds, median/IQR shading, and open markers for non-converged eps sweep points; visually verified V2 ot_benchmark.png via view_file.

## Post-Remediation Verification

7 seeds (warmed, single-threaded BLAS): N=80 median runtime Exact EMD (Assignment) 0.417ms vs Sliced Wasserstein 0.425ms vs Log-Sinkhorn 6.938ms vs Sinkhorn Divergence 197.948ms vs Exact EMD (HiGHS LP) 6662.256ms; N=192 Sliced Wasserstein 0.903ms vs Exact EMD (Assignment) 2.957ms vs Log-Sinkhorn 18.435ms vs Sinkhorn Divergence 485.651ms; d=64 relative error vs Exact W2^2: Debiased S_eps 0.0713 vs Biased Sinkhorn 0.0713 vs isotropic-scaled SW2 0.9189.
