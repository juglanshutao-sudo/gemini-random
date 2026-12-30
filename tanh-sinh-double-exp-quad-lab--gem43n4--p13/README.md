# Tanh-Sinh 双指数积分 vs 经典开型求积规则探索实验

- **项目编号**：`tanh-sinh-double-exp-quad-lab--gem43n4--p13`（Batch `20261231-gem-43n4` / `P13`）
- **分类**：D — 探索性数值算法对比研发（多基线+12种子+配对t检验）
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3，独立评审数：3）

## 项目简介

在精确函数评估次数与全开型区间 (0,1) 公平设定下，对比 Tanh-Sinh、Gauss-Legendre、Fejér 第一规则与复合中点法在端点奇异与光滑振荡积分上的精度（12 种子，0/12 截断）。

## 探索实验官方结论

- **官方结论标签**：`有条件成立`（`CONDITIONALLY SUPPORTED`）
- **统计依据**：Under exact function-evaluation parity across 4 strictly open quadrature rules (33 singular, 11 smooth oscillatory), Tanh-Sinh wins 3/3 baselines on endpoint-singular integrands (vs Gauss-Legendre t=-16.9296, vs Fejer-First t=-17.1439) and 0/3 on smooth oscillatory integrands (where Gauss-Legendre & Fejer-First outperform Tanh-Sinh).
- **产物文件**：`experiment.py`、`results.json`、`benchmark_plot.png`

## V0–V3 迭代与评审修复记录

- **V0**：与历史 672 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 3 份独立子智能体严格评审。
- **V3**：V3 按 3 名独立评审意见将闭型 Simpson 替换为严格开型 Fejér 第一规则、按节点数缩放 Tanh-Sinh 截断界 t_max，并调整光滑振荡频率至 [14,20]（n=11）彻底消除 Gauss-Legendre 截断（0/12）；端点奇异胜 3/3、光滑振荡胜 0/3，结论为「有条件成立」。

## 权威参考（≥3）

- [H. Takahasi & M. Mori, Double Exponential Formulas for Numerical Integration (RIMS, 1974)](https://ems.press/journals/prims/articles/2246)
- [D. H. Bailey, K. Jeyabalan & X. S. Li, A Comparison of Three High-Precision Quadrature Schemes (2005)](https://www.davidhbailey.com/dhbpapers/quadrature-exp.pdf)
- [L. N. Trefethen, Is Gauss Quadrature Better than Clenshaw-Curtis? (SIAM Review, 2008)](https://epubs.siam.org/doi/10.1137/060659831)
