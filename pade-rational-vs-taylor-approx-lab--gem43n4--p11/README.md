# Padé [4/4] 有理逼近 vs 多项式与样条（9 自由度）探索实验

- **项目编号**：`pade-rational-vs-taylor-approx-lab--gem43n4--p11`（Batch `20261231-gem-43n4` / `P11`）
- **分类**：D — 探索性数值算法对比研发（多基线+12种子+配对t检验）
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3，独立评审数：3）

## 项目简介

在精确 9 自由度下对比 Padé [4/4] 与 Taylor 8 次、Chebyshev 8 次、9 点三次样条在近极点亚纯函数与整函数两类区间的 L∞ 逼近误差（12 种子，0/12 截断）。

## 探索实验官方结论

- **官方结论标签**：`有条件成立`（`CONDITIONALLY SUPPORTED`）
- **统计依据**：At 9-DOF parity on [-1,1] (noting local-derivative oracle for Pade/Taylor vs nodal-sample oracle for Chebyshev/Spline), Pade [4/4] wins 3/3 baselines on near-pole meromorphic functions (t=-106.807 vs Taylor, -35.288 vs Chebyshev, -88.5825 vs Spline) and 0/3 on entire functions (where Chebyshev beats Pade).
- **产物文件**：`experiment.py`、`results.json`、`benchmark_plot.png`

## V0–V3 迭代与评审修复记录

- **V0**：与历史 672 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 3 份独立子智能体严格评审。
- **V3**：V3 按 3 名独立评审意见改用标准库 math.factorial、修正注释与明确标注局部导数预言机（Padé/Taylor）vs 节点采样预言机（Chebyshev/Spline）差异；12 种子 0 截断，结论为「有条件成立」。

## 权威参考（≥3）

- [G. A. Baker & P. Graves-Morris, Padé Approximants (Cambridge University Press, 1996)](https://www.cambridge.org/core/books/pade-approximants/)
- [L. N. Trefethen, Approximation Theory and Approximation Practice (SIAM, 2019)](https://people.maths.ox.ac.uk/trefethen/ATAP/)
- [SciPy Documentation: scipy.interpolate.pade](https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.pade.html)
