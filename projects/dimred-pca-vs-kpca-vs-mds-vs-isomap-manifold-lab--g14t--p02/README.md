# 流形学习与非线性降维对比实验室 (PCA vs Kernel PCA vs MDS vs Isomap)

- **批次 / 槽位**: `20261230-g14t` / `P02`
- **类别 / 标签**: `E` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness / Math-Code / Stats-Charts)
- **视觉复验**: `passed_real_png_visual_inspection`

## 项目简介

从零实现 SVD-PCA、无监督中位数带宽 RBF Kernel PCA、经典欧氏 MDS 与测地线 Isomap，在 4 类几何流形（线性子空间、瑞士卷 Swiss Roll、S-Curve、含噪螺旋线）上系统量化 Trustworthiness T(15)、Continuity C(15)、内蕴参数 Spearman 相关性及单线程墙钟耗时。

## 核心机制

采用中心化 Gram 距离矩阵消除大坐标偏移灾难性相消，Isomap 采用编译态 scipy.sparse.csgraph.shortest_path 与连通分量检测实现与 LAPACK SVD/eigh 公平计时，并将评估邻域 eval_k=15 与 Isomap 构图邻域 isomap_k=7 解耦。

## V2–V3 实测结果与验收结论

单线程 BLAS（N=420, 6 seeds, eval_k=15, isomap_k=7, 全部 n_components_max=1）实测：线性子空间上 PCA 与 Classical MDS 数学等价均达 T=1.0000/C=1.0000（PCA 0.15ms vs MDS 16.62ms）；瑞士卷（h=16）上 Isomap(k=7) 完整展开流形，取得 T(15)=0.9974、C(15)=0.9931 与内蕴 Spearman ρ=0.9995（79.80ms），大幅领先 PCA/MDS（T=0.9336, ρ=0.2218）与 RBF kPCA（T=0.9175, ρ=0.1410）；S-Curve 上 Isomap 达 T=0.9977（ρ=0.9994）优于 PCA（0.9473）；含噪螺旋线上 Isomap 达 T=0.9998（ρ=1.0000, 49.83ms）。

## V2 独立对抗评审整改摘要

- 修复 Isomap 在 n_neighbors>=n-1 时的 np.argpartition 越界崩溃、pairwise_sq_dists 大偏移相消误差以及 trustworthiness_continuity 在 n<=2 或重复点下的除零与自排名缺陷。
- 将 Isomap 纯 Python Dijkstra 替换为编译态 scipy.sparse.csgraph.shortest_path 并校准瑞士卷长宽比（h=16, N=420, k=7），解耦 eval_k=15 并新增内蕴 Spearman ρ 指标。
- 图表全面摒弃截断柱状图与对数柱状图，改用三面板点+IQR 误差棒（errorbar）并标注 PCA≡Classical MDS 说明，经 view_file 视觉复验无遮挡。

## 参考项目与文献

- https://www.mlpack.org/papers/kpca.pdf
- https://direct.mit.edu/neco/article/10/5/1299/6193/Nonlinear-Component-Analysis-as-a-Kernel
- https://pubmed.ncbi.nlm.nih.gov/11125149/
- https://scikit-learn.org/stable/modules/manifold.html
- https://scikit-learn.org/stable/modules/generated/sklearn.decomposition.KernelPCA.html
