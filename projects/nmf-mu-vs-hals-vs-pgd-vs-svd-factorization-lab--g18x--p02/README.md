# 非负矩阵分解 (NMF) 优化器收敛与稀疏性实验室 (MU vs HALS vs NeNMF-PGD vs SVD)

- **槽位 / 批次**: `P02` / `20261230-g18x`
- **分类**: `E` | **探索研发**: `是` | **真实需求**: `否`
- **入口**: `src/run_benchmark.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `passed_real_png_visual_inspection`）

## 简介

在共享随机初始化与固定迭代预算（rank=8, max_iter=120, 8 种子）下，跨稀疏部件（sparse_parts）、稠密含噪（dense_noisy）与病态谱（ill_conditioned）三类矩阵，对比乘性更新（MU）、分层交替最小二乘（HALS）、NeNMF 投影梯度（NeNMF-PGD）、NNDSVDa 初始化 HALS 与无约束 SVD 下界的重构误差、Hoyer 部件稀疏度与单线程耗时。

## 核心机制

新增 NNDSVDa 初始化 HALS 对照以量化确定性初始化对病态谱的收益；统一用无约束截断 SVD 给出 Frobenius 误差理论下界，并以 Hoyer 指标衡量基矩阵 W 的部件可解释性。

## V2–V3 实测结果与验收结论

8 种子实测：sparse_parts（真实 W 稀疏度 0.706）下 HALS（err=0.0106, sp=0.701, 8.04 ms）与 NeNMF-PGD（err=0.0106, sp=0.701, 10.96 ms）逼近 SVD 下界（0.0106）且远比 SVD（sp=0.402）稀疏；dense_noisy 下 MU 退化（0.0484）而 HALS（0.0218）/NeNMF-PGD（0.0214）紧贴 SVD（0.0186）；ill_conditioned 下 HALS (NNDSVDa) 以 0.0048 较随机初始化 HALS（0.0100）降误差 2.1×、较 NeNMF-PGD（0.0164）降 3.4×、较 MU（0.0302）降 6.3×。

## V2 独立对抗评审整改摘要

- 引入 HALS (NNDSVDa) 与真实 W 稀疏度基准线，验证确定性初始化在病态谱上的关键增益。
- 统一 8 种子共享随机初值与单线程耗时统计（中位数 + IQR），消除不同初始化带来的方差混淆。
- 重构误差与 Hoyer 稀疏度图表完成 view_file 实图复验，标签清晰无重叠。

## 参考项目与文献

- https://pubmed.ncbi.nlm.nih.gov/10548103/
- https://proceedings.neurips.cc/paper/1861-algorithms-for-non-negative-matrix-factorization.pdf
- https://globals.ieice.org/en_transactions/fundamentals/10.1587/transfun.E92.A.708/_p
- https://direct.mit.edu/neco/article/19/10/2756/7222/Projected-Gradient-Methods-for-Nonnegative-Matrix
- https://scikit-learn.org/stable/modules/generated/sklearn.decomposition.NMF.html
