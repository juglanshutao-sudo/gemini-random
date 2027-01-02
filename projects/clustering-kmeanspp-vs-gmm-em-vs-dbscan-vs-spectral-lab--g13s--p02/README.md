# 聚类算法几何流形对比实验室 (k-Means++ vs GMM-EM vs DBSCAN vs Spectral)

- **批次 / 槽位**: `20261230-g13s` / `P02`
- **类别 / 标签**: `E` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness / Math-Code / Stats-Charts)
- **视觉复验**: `passed_real_png_visual_inspection`

## 项目简介

从零实现 k-Means++、全协方差 Cholesky GMM-EM、无监督自动半径 DBSCAN 与归一化图拉普拉斯谱聚类（Ng-Jordan-Weiss），在 4 类典型几何分布（各向同性团块、各向异性椭圆、同心圆环、双月流形）上系统量化 ARI 精度与运行耗时权衡。

## 核心机制

采用统一 n_init=5 多起点初始化策略与无监督 85% 分位 k-NN 距离自动估计 DBSCAN 半径（杜绝依赖真实标签的 Oracle 调参），以 8 随机种子统计受界中位数（Median）与四分位距（IQR）。

## V2–V3 实测结果与验收结论

8 种子（N=360, n_init=5, 单线程 BLAS）实测：各向同性团块上 k-Means++（ARI=1.000, 0.996ms）、GMM（1.000, 5.918ms）与 Spectral（1.000, 9.282ms）均满贯；各向异性椭圆上 GMM-EM（ARI=1.000, 31.893ms）与 Spectral（1.000, 9.201ms）完全碾压 k-Means++（0.3291）；在非凸同心圆环与双月流形上，Spectral 均达 ARI=1.000（8.581ms / 8.557ms），无监督 DBSCAN(Auto-eps) 分别达 0.5563 与 0.7552（约 2.67ms），而 k-Means++ 崩溃至 -0.0003 与 0.3098。

## V2 独立对抗评审整改摘要

- 移除 DBSCAN 按数据集硬编码 Oracle eps，改为无监督 85% 分位 k-NN 距离启发式 auto_dbscan_eps，确保跨方法公平性。
- 将 GMM-EM 升级为匹配 n_init=5 多起点与 Cholesky 稳定对数似然计算，消除协方差奇异崩溃与初始化不公。
- 图表改用受界 Median/IQR 误差棒（不越过 ARI=1.0 上界）与顶部共享图例，经 view_file 视觉复验无重叠。

## 参考项目与文献

- https://theory.stanford.edu/~sergei/papers/kMeansPP-soda.pdf
- https://academic.oup.com/jrsssb/article/39/1/1/7027539
- https://file.biolab.si/papers/1996-DBSCAN-KDD.pdf
- https://papers.neurips.cc/paper/2092-on-spectral-clustering-analysis-and-an-algorithm.pdf
- https://arxiv.org/abs/0711.0189
- https://scikit-learn.org/stable/modules/clustering.html
