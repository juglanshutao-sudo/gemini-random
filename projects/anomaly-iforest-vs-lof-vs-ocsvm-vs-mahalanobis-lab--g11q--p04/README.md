# Unsupervised Anomaly Detection Lab: Mahalanobis vs RobustMahal vs Isolation Forest vs LOF vs OC-SVM

- **批次 / 槽位**: `20261230-g11q` / `P04`
- **类别 / 标签**: `E` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness + Math/Code + Stats/Charts)
- **视觉复验**: `verified_via_view_file`

## 项目简介

15-seed pure-NumPy/SciPy unsupervised anomaly detection benchmark evaluating Classical Mahalanobis, Iterative Trimmed RobustMahal, Isolation Forest, Local Outlier Factor (LOF), and FISTA One-Class SVM across 4 geometric regimes.

## 核心机制

Iterative C-step trimmed RobustMahal covariance estimator, tie-aware grouped-threshold ROC-AUC and PR-AUC metrics, FISTA-accelerated OC-SVM with 0<nu<=1 & n>=2 guards, pooled median+IQR latency trade-off plot with zero label clipping.

## V2–V3 实测结果与验收结论

15 seeds (400 inliers + 25 outliers, chance PR-AUC=0.059): global_elliptical RobustMahal 0.999 PR-AUC (0.33ms) > LOF 0.995 (1.80ms) > Mahalanobis 0.968 > OC-SVM 0.960 > IForest 0.938; multi_density_local LOF 0.915 vs IForest 0.201, OC-SVM 0.138, RobustMahal 0.067; nonconvex_ring LOF 0.914 vs OC-SVM 0.593, IForest 0.254, Mahalanobis 0.031 (ROC 0.00); high_dim_noise (20D) RobustMahal 0.951 (+0.336 over classical Mahalanobis 0.615), LOF 0.898, OC-SVM 0.614, IForest 0.350.

## V2 独立对抗评审整改摘要

- Added score_robust_mahalanobis (iterative C-step trimmed covariance), fixed tie-handling in roc_auc_pure/pr_auc_pure, and upgraded OC-SVM to FISTA with nu/n guards.
- Fixed BLOCKER clipped 'IForest' label on Panel 3 and legend occlusion on Panel 2 via shared top legend, '0.00' callout on zero-height Mahalanobis ring bar, and ceiling/chance baselines.
- Visually verified V2 anomaly_benchmark.png via view_file.

## 参考项目与文献

- https://www.semanticscholar.org/paper/Isolation-Forest-Liu-Ting/00a1077d298f2917d764eb729ab1bc86af3bd241
- https://www.semanticscholar.org/paper/LOF%3A-identifying-density-based-local-outliers-Breunig-Kriegel/a7c828184693a453a6c82867dee233ed054b2012e
- https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/tr-99-87.pdf
- https://github.com/yzhao062/pyod
- https://scikit-learn.org/stable/modules/outlier_detection.html
- https://arxiv.org/abs/2206.09426
