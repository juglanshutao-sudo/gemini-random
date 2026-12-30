# 非凸双月流形与各向异性高斯簇下的无监督聚类（K-Means++/GMM-EM/DBSCAN/Spectral-RBF）探索实验室

- **项目编号**：`dbscan-kmeans-gmm-spectral-cluster-lab--gem35d2--p15`
- **批次与槽位**：`20261231-gem-35d2` / `P15`（类别 D：探索研发与对照基准实验室）
- **入口文件**：`experiment.py`
- **独立评审份数**：3
- **官方实验结论**：`有条件成立`

## 摘要

在 12 组固定种子（3501..3512）下以精确 ARI 对比 4 种聚类算法：非凸双月流形中 Spectral-RBF（0.9428±0.0450）与 DBSCAN（0.7500±0.4523）显著优于 K-Means++（0.2471±0.0159, t=61.0934 与 3.9678）；各向异性拉长高斯簇中 GMM-EM（0.6684±0.4319）显著反超 K-Means++（0.0216±0.0181, t=5.1976）、DBSCAN（0.0781±0.2696, t=4.5349）与 Spectral-RBF（0.1511±0.0727, t=4.0503）。官方结论：有条件成立。

## 迭代记录（V0—V3）

- **V0**：零重叠立项与协调分支登记。
- **V1**：核心代码实现、自动化验证与基准实验。
- **V2**：3 名独立评审员认可「有条件成立」的机制反转，同时指出 DBSCAN/GMM-EM 存在双峰坍塌方差、缺少 Spectral vs DBSCAN 与 GMM vs Spectral 配对检验，且初版图表 0.750 标签与子图标题重叠。
- **V3**：在 GMM-EM 中引入 log-sum-exp 数值稳定计算、补充中位数/IQR 与 2 项缺失配对检验、动态扩展图表 ylim 彻底消除标题重叠并重新视觉复核通过。

## 权威参照

- [Ester, M. et al. (1996) — A Density-Based Algorithm for Discovering Clusters (DBSCAN), KDD](https://aaai.org/papers/kdd96-037/)
- [Ng, A. Y., Jordan, M. I., & Weiss, Y. (2001) — On Spectral Clustering: Analysis and an algorithm, NeurIPS](https://proceedings.neurips.cc/paper/2001/hash/801272ee79cfde7fa5960571fee36b9b-Abstract.html)
- [Arthur, D. & Vassilvitskii, S. (2007) — k-means++: The Advantages of Careful Seeding, SODA](https://dl.acm.org/doi/10.5555/1283383.1283494)
