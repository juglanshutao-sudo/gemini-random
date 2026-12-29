# Review & Remediation Log — P02 (prune-magnitude-vs-wanda-vs-sparsegpt-lab--g8m3--p02)

- **Batch**: `20261230-g8m3`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `verified_via_view_file`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Corrected OBS saliency formula comment (W_ij^2 / R_jj^2) and added sparsity, 2:4 divisibility, block_size, and singular-Hessian guards.
- Added median runtime (ms) and cosine_std tracking across 5 seeds.
- Anchored bar value labels strictly above mean+SD error bars (visually verified via view_file).

## Post-Remediation Verification

d_in=256, d_out=128, 2:4 sparsity (5 seeds): isotropic Magnitude 0.1329 (0.46ms) vs Wanda 0.1329 (0.59ms) vs SparseGPT 0.1483 (6.17ms); outlier_channels Magnitude 0.7677 vs Wanda 0.1485 vs SparseGPT 0.1635; correlated_outliers Magnitude 0.7638 vs Wanda 0.1490 vs SparseGPT 0.0590 (12.9x lower MSE than Magnitude, 2.5x lower than Wanda).
