# Review & Remediation Log — P02 (dimred-pca-vs-kpca-vs-mds-vs-isomap-manifold-lab--g14t--p02)

- **Batch**: `20261230-g14t`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 修复 Isomap 在 n_neighbors>=n-1 时的 np.argpartition 越界崩溃、pairwise_sq_dists 大偏移相消误差以及 trustworthiness_continuity 在 n<=2 或重复点下的除零与自排名缺陷。
- 将 Isomap 纯 Python Dijkstra 替换为编译态 scipy.sparse.csgraph.shortest_path 并校准瑞士卷长宽比（h=16, N=420, k=7），解耦 eval_k=15 并新增内蕴 Spearman ρ 指标。
- 图表全面摒弃截断柱状图与对数柱状图，改用三面板点+IQR 误差棒（errorbar）并标注 PCA≡Classical MDS 说明，经 view_file 视觉复验无遮挡。

## Post-Remediation Verification

单线程 BLAS（N=420, 6 seeds, eval_k=15, isomap_k=7, 全部 n_components_max=1）实测：线性子空间上 PCA 与 Classical MDS 数学等价均达 T=1.0000/C=1.0000（PCA 0.15ms vs MDS 16.62ms）；瑞士卷（h=16）上 Isomap(k=7) 完整展开流形，取得 T(15)=0.9974、C(15)=0.9931 与内蕴 Spearman ρ=0.9995（79.80ms），大幅领先 PCA/MDS（T=0.9336, ρ=0.2218）与 RBF kPCA（T=0.9175, ρ=0.1410）；S-Curve 上 Isomap 达 T=0.9977（ρ=0.9994）优于 PCA（0.9473）；含噪螺旋线上 Isomap 达 T=0.9998（ρ=1.0000, 49.83ms）。
