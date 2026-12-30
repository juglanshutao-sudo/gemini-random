# 探索研发：多项式插值 Runge 现象与节点策略（等距 Lagrange/Newton vs Chebyshev 重心 vs 自然三次样条）基准实验室

- **项目 ID**：`poly-interp-lagrange-newton-chebyshev-lab--gem22c9--p11`
- **所属批次**：`20261230-gem-22c9`（槽位 `P11`）
- **分类**：E — 探索性算法与基准研究
- **定位与评审**：探索研发（3 名独立评审，官方结论：`部分成立`）
- **入口文件**：`poly_interp_lab.py`

## 项目简介

12 种子可复现实验在扰动 Runge 函数族（d=8,14,20）上对比等距 Lagrange、等距 Newton 差商、第二类 Chebyshev 重心插值与 Thomas 算法自然三次样条的最大绝对误差与收敛速率。

## 运行与验证

运行 `python3 poly_interp_lab.py --self-test` 或 `python3 poly_interp_lab.py` 复现 12 种子基准与图表。

## V0–V3 迭代记录

- **V0**：完成历史 336 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-22c9。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：3 名独立评审确认自然三次样条 Thomas 算法边界条件（S''(a)=S''(b)=0）、Chebyshev 重心权重与 Runge 发散/收敛数据全部精确，官方结论「部分成立」诚实无误：d=20 等距 Lagrange 误差 33.21 较 Chebyshev 0.0298 恶化 1,115.16×（H1 通过），但因 Runge 函数极点贴近实轴，自然三次样条（0.00854）反超 d=20 Chebyshev（比值 0.29，H2 未通过）。
- **V3**：保持经 3 名独立评审复核的 12 种子精确实验数据与可视化图表，官方结论诚实维持「部分成立」。

## 权威参照

- [Carl Runge (1901) — Über empirische Funktionen und die Interpolation zwischen äquidistanten Ordinaten](https://en.wikipedia.org/wiki/Runge%27s_phenomenon)
- [Berrut & Trefethen (2004) — Barycentric Lagrange Interpolation (SIAM Review 46)](https://epubs.siam.org/doi/10.1137/S0036144502417715)
- [Lloyd N. Trefethen (2013) — Approximation Theory and Approximation Practice (SIAM)](https://people.maths.ox.ac.uk/trefethen/ATAP/)
