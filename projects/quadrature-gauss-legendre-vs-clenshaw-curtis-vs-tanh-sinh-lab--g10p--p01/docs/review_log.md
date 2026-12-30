# Review & Remediation Log — P01 (quadrature-gauss-legendre-vs-clenshaw-curtis-vs-tanh-sinh-lab--g10p--p01)

- **Batch**: `20261230-g10p`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `verified_via_view_file`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Removed closed-rule eps=1e-12 endpoint hack; reported honest inf for Simpson/Clenshaw-Curtis on f(0)=inf with yellow Panel 2 callout.
- Upgraded Clenshaw-Curtis to true O(n log n) FFT Waldvogel weights and Tanh-Sinh to log2(n)-scaled t_max, trapezoidal half-weights, and overflow-free sech^2.
- Separated setup_ms vs eval_ms timing and visually verified V2 quadrature_benchmark.png via view_file.

## Post-Remediation Verification

n=65 (cached, single-threaded BLAS): runge_smooth Gauss-Legendre 6.237e-12 (setup 0.824ms) vs Clenshaw-Curtis 2.860e-11 (setup 0.010ms, 82x faster setup) vs Simpson 9.100e-09 vs Tanh-Sinh 3.481e-03; endpoint_singularity Tanh-Sinh 0.000e+00 (exact float64) vs Gauss-Legendre 1.329e-02 (Simpson/Clenshaw-Curtis INF at f(0)); oscillatory_cos20 Clenshaw-Curtis 5.551e-17 vs Gauss-Legendre 3.580e-15 vs Simpson 1.176e-04.
