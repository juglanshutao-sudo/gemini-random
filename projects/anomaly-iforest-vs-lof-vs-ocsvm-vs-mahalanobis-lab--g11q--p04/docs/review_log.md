# Review & Remediation Log — P04 (anomaly-iforest-vs-lof-vs-ocsvm-vs-mahalanobis-lab--g11q--p04)

- **Batch**: `20261230-g11q`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `verified_via_view_file`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Added score_robust_mahalanobis (iterative C-step trimmed covariance), fixed tie-handling in roc_auc_pure/pr_auc_pure, and upgraded OC-SVM to FISTA with nu/n guards.
- Fixed BLOCKER clipped 'IForest' label on Panel 3 and legend occlusion on Panel 2 via shared top legend, '0.00' callout on zero-height Mahalanobis ring bar, and ceiling/chance baselines.
- Visually verified V2 anomaly_benchmark.png via view_file.

## Post-Remediation Verification

15 seeds (400 inliers + 25 outliers, chance PR-AUC=0.059): global_elliptical RobustMahal 0.999 PR-AUC (0.33ms) > LOF 0.995 (1.80ms) > Mahalanobis 0.968 > OC-SVM 0.960 > IForest 0.938; multi_density_local LOF 0.915 vs IForest 0.201, OC-SVM 0.138, RobustMahal 0.067; nonconvex_ring LOF 0.914 vs OC-SVM 0.593, IForest 0.254, Mahalanobis 0.031 (ROC 0.00); high_dim_noise (20D) RobustMahal 0.951 (+0.336 over classical Mahalanobis 0.615), LOF 0.898, OC-SVM 0.614, IForest 0.350.
