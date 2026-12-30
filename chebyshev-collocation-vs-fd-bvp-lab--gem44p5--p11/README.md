# Chebyshev 谱配点法 vs Numerov 四阶差分与 P1 有限元（15 内部自由度 BVP）探索实验

- **项目编号**：`chebyshev-collocation-vs-fd-bvp-lab--gem44p5--p11`（Batch `20261231-gem-44p5` / `P11`）
- **分类**：D — 探索性数值算法对比研发（多基线+12种子+配对t检验）
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3，独立评审数：3）

## 项目简介

在精确 15 内部自由度（DOF）同预算下，通过 12 个随机种子对比 Chebyshev 谱配点、Numerov 四阶差分、二阶中心差分与 Galerkin P1 有限元在光滑解析与弱正则 C^(2,p-2) 两类两点边值问题上的 L∞ 精度。

## 探索实验官方结论

- **官方结论标签**：`有条件成立`（`CONDITIONALLY SUPPORTED`）
- **统计依据**：At exact 15-interior-DOF parity on [-1,1], Chebyshev spectral collocation wins 3/3 baselines on smooth analytic BVPs (vs Numerov FD4 t=-36.196) and 1/3 on weak-regularity C^(2,p-2) BVPs.
- **产物文件**：`experiment.py`、`results.json`、`benchmark_plot.png`

## V0–V3 迭代与评审修复记录

- **V0**：与历史 688 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 3 份独立子智能体严格评审。
- **V3**：V3 按 3 名独立评审意见将弱正则区间精确标注为 C^(2,p-2)（二阶导数 Hölder 连续、三阶导数奇异）并在 results.json 中明确记录 15-DOF 对等 vs 稠密 O(N³)/三对角 O(N) 计算量差异；12 种子 0/12 截断，结论为「有条件成立」。

## 权威参考（≥3）

- [L. N. Trefethen, Spectral Methods in MATLAB (SIAM, 2000)](https://people.maths.ox.ac.uk/trefethen/spectral.html)
- [J. P. Boyd, Chebyshev and Fourier Spectral Methods (Dover, 2001)](https://websites.umich.edu/~jpboyd/BOOK_Spectral2000.html)
- [R. J. LeVeque, Finite Difference Methods for Ordinary and Partial Differential Equations (SIAM, 2007)](https://epubs.siam.org/doi/book/10.1137/1.9780898717839)
