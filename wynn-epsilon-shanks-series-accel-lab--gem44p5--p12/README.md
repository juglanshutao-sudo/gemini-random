# Wynn ε（Shanks）非线性级数加速 vs Levin u 变换与迭代 Aitken（11 项同预算）探索实验

- **项目编号**：`wynn-epsilon-shanks-series-accel-lab--gem44p5--p12`（Batch `20261231-gem-44p5` / `P12`）
- **分类**：D — 探索性数值算法对比研发（多基线+12种子+配对t检验）
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3，独立评审数：3）

## 项目简介

在严格 11 项部分和同预算下，对比 Wynn ε 算法、Levin u 变换、迭代 Aitken Δ² 与直接部分和在慢收敛交错级数与单调幂律级数两类问题上的 12 种子加速精度（0/12 截断）。

## 探索实验官方结论

- **官方结论标签**：`部分成立`（`PARTIALLY SUPPORTED`）
- **统计依据**：Given exact 11-term parity against strong general-purpose baselines (Levin u-transform & Iterated Aitken), Wynn's epsilon wins 1/3 baselines on slow alternating series (vs Levin-u t=53.1678) and 1/3 on monotone power-law series (where Levin u-transform dominates Wynn epsilon).
- **产物文件**：`experiment.py`、`results.json`、`benchmark_plot.png`

## V0–V3 迭代与评审修复记录

- **V0**：与历史 688 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 3 份独立子智能体严格评审。
- **V3**：V3 按 3 名独立评审意见剔除不公平的 Euler 变换基线，换入通用强基线 Levin u 变换并将单步 Aitken 升级为迭代 Aitken Δ²；真实实验显示 Levin u 在交错（-12.69 vs -8.94）与单调（-8.99 vs -0.75）双区间均显著胜出 Wynn ε，诚实更新官方结论为「部分成立」（0/12 截断）。

## 权威参考（≥3）

- [P. Wynn, On a Device for Computing the e_m(S_n) Transformation (MTAC, 1956)](https://www.ams.org/journals/mcom/1956-10-054/S0025-5718-1956-0084056-6/)
- [D. Levin, Development of Non-Linear Transformations for Improving Convergence of Sequences (IJCM, 1973)](https://www.tandfonline.com/doi/abs/10.1080/00207167308803075)
- [E. J. Weniger, Nonlinear Sequence Transformations for the Acceleration of Convergence (Comput. Phys. Rep., 1989)](https://arxiv.org/abs/math/0306302)
