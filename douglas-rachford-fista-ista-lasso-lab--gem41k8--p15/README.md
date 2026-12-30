# LASSO 分裂优化求解器（Douglas-Rachford vs FISTA vs ISTA vs 次梯度）等耗时 12 种子实验室

- **项目 ID**：`douglas-rachford-fista-ista-lasso-lab--gem41k8--p15`
- **批次**：`20261231-gem-41k8`（槽位 `P15`）
- **分类**：D — 探索研发与对照基准实验室
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **官方结论**：`部分成立`

## 简介

在 2.5ms 严格等墙钟预算与求解器无关 KKT 残差（0/12 截断）下对比 Woodbury Cholesky Douglas-Rachford、FISTA、ISTA 与次梯度法。高相关设计（ρ=0.92）下 DRS（log10KKT=-1.65，23 iter）显著优于 ISTA（-1.17，t=-9.26）与次梯度（-0.38，t=-25.37），但同耗时下 FISTA 跑 125 iter 达到 -2.31（t=+11.86 反超 DRS）；各向同性设计下 FISTA/ISTA 均优于 DRS。官方结论：部分成立。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、权威参照调研与 `lab/coordination` 登记。
- **V1**：完成 `experiment.py` 核心实现与自动化测试/基准实验。
- **V2**：完成 3 名独立只读评审员代码/安全/统计审计。
- **V3**：3 名独立评审一致指出 V1 固定迭代数对 FISTA 不公平（DRS 慢 8.4×）且各向同性 12/12 种子触及 1e-15 截断（CRITICAL/MAJOR）；V3 彻底重构为 Woodbury m×m 分解 + 2.5ms 等墙钟预算 + 求解器无关 KKT 残差（0/12 截断），结论诚实修正为『部分成立』并重新视觉验收图表。

## 权威参照

- [Combettes, P. L. & Pesquet, J.-C. (2011) — Proximal Splitting Methods in Signal Processing, Springer](https://arxiv.org/abs/0912.3522)
- [Beck, A. & Teboulle, M. (2009) — A Fast Iterative Shrinkage-Thresholding Algorithm (FISTA), SIAM J. Imaging Sci.](https://epubs.siam.org/doi/10.1137/080716542)
- [Boyd, S. et al. (2011) — Distributed Optimization and Statistical Learning via ADMM, Foundations & Trends ML](https://web.stanford.edu/~boyd/papers/admm_distr_stats.html)
