# Review & Remediation Log — P01 (gp-cholesky-vs-nystrom-vs-rff-regression-lab--g12r--p01)

- **Batch**: `20261230-g12r`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `verified_via_view_file`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Aligned Gaussian NLL scoring to noisy test observations y_te_noisy while tracking latent RMSE on noiseless f(X_te), and equalized basis budgets (M=D=96) up to N=2400.
- Replaced 3D distance tensor allocation with scipy.spatial.distance.cdist and cKDTree LocalKNN lookup, and added strict kernel/var>0/shape/finiteness guards.
- Split Panel 3 into dedicated RMSE and Noisy-Target NLL panels with IQR error bars and added O(N^3)/O(N) reference slopes; visually verified V2 gp_benchmark.png via view_file.

## Post-Remediation Verification

8 seeds (single-thread BLAS, equal rank M=D=96): at N=2400 ExactGP=292.48ms vs Nystrom(M=96)=3.77ms (77.6x speedup) vs RFF(D=96)=6.09ms (48.0x speedup); at N=1000 Latent Test RMSE ExactGP=0.097, Nystrom=0.113, LocalKNN=0.150, RFF=0.178; Noisy-Target Gaussian NLL ExactGP=-0.064, Nystrom=-0.048, LocalKNN=0.048, RFF=0.239.
