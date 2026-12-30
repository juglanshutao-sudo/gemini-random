# 熵正则最优传输矩阵缩放（Log-Domain Sinkhorn vs Primal/IPF）12 种子对照实验室

- **项目编号**：`sinkhorn-bregman-ipf-matrix-scaling-lab--gem40j7--p12`
- **批次 / 槽位**：`20261231-gem-40j7` / `P12`
- **类别**：`D`（探索研发与对照基准实验室）
- **入口文件**：`experiment.py`
- **独立评审人次**：3
- **官方结论**：`有条件成立`

## 项目简介

在 32×32 病态代价矩阵（12 种子 4001..4012, 200 轮迭代）上对比对数域稳定 Sinkhorn、标准原域 Sinkhorn、交替行列缩放与单步贪心启发式。小正则 ε=0.015 下原域与交替缩放 12/12 全部 NaN 下溢崩溃，Log-Sinkhorn 保持 0/12 崩溃（精确符号检验 p=2.44e-4）并显著优于单步启发式（t=-27.27）；中等正则 ε=0.15 下精度一致（L1=3.22e-4, 差异<1e-12）但原域 Sinkhorn 快约 12 倍（0.44ms vs 5.24ms）。官方结论：有条件成立。

## 迭代记录（V0—V3）

- **V0**：完成零重叠核查与 `lab/coordination` 登记。
- **V1**：完成核心实现与自动化测试/基准实验。
- **V2**：完成 3 名独立只读评审员深度审查。
- **V3**：V2 独立评审指出 ε=0.015 使用 2.0 哨兵值做配对 t 检验会扭曲方差且 ε=0.15 机器精度噪声产生虚高 t 值；V3 将崩溃率改为精确可靠性符号检验、加入 1e-12 死区并在图表中以斜线纹理清晰区分 NaN 崩溃柱，复验与图表视觉审核通过。

## 权威参照

- [Cuturi, M. (2013) — Sinkhorn Distances: Lightspeed Computation of Optimal Transport, NeurIPS](https://papers.nips.cc/paper/2013/hash/af21d0c97db2e27e13572cbf59eb343d-Abstract.html)
- [Peyré, G. & Cuturi, M. (2019) — Computational Optimal Transport, Foundations and Trends in ML](https://arxiv.org/abs/1803.00567)
- [Schmitzer, B. (2019) — Stabilized Sparse Scaling Algorithms for Entropy Regularized Transport Problems, SIAM J. Sci. Comput.](https://epubs.siam.org/doi/10.1137/16M1106018)
