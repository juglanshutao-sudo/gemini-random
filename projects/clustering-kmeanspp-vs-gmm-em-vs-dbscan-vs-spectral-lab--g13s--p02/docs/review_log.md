# Review & Remediation Log — P02 (clustering-kmeanspp-vs-gmm-em-vs-dbscan-vs-spectral-lab--g13s--p02)

- **Batch**: `20261230-g13s`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 移除 DBSCAN 按数据集硬编码 Oracle eps，改为无监督 85% 分位 k-NN 距离启发式 auto_dbscan_eps，确保跨方法公平性。
- 将 GMM-EM 升级为匹配 n_init=5 多起点与 Cholesky 稳定对数似然计算，消除协方差奇异崩溃与初始化不公。
- 图表改用受界 Median/IQR 误差棒（不越过 ARI=1.0 上界）与顶部共享图例，经 view_file 视觉复验无重叠。

## Post-Remediation Verification

8 种子（N=360, n_init=5, 单线程 BLAS）实测：各向同性团块上 k-Means++（ARI=1.000, 0.996ms）、GMM（1.000, 5.918ms）与 Spectral（1.000, 9.282ms）均满贯；各向异性椭圆上 GMM-EM（ARI=1.000, 31.893ms）与 Spectral（1.000, 9.201ms）完全碾压 k-Means++（0.3291）；在非凸同心圆环与双月流形上，Spectral 均达 ARI=1.000（8.581ms / 8.557ms），无监督 DBSCAN(Auto-eps) 分别达 0.5563 与 0.7552（约 2.67ms），而 k-Means++ 崩溃至 -0.0003 与 0.3098。
