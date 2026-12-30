# Levenberg-Marquardt vs Gauss-Newton 非线性最小二乘探索实验

- **项目编号**：`levmar-gauss-newton-nonlinear-lsq-lab--gem43n4--p12`（Batch `20261231-gem-43n4` / `P12`）
- **分类**：D — 探索性数值算法对比研发（多基线+12种子+配对t检验）
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3，独立评审数：3）

## 项目简介

在精确雅可比评估预算下对比 Levenberg-Marquardt、Pure/Damped Gauss-Newton 与梯度下降在病态（中位 κ≈2.2×10⁵）与良态（中位 κ≈35.8）双指数拟合上的残差收敛性（12 种子，同步记录残差评估次数，0/12 截断）。

## 探索实验官方结论

- **官方结论标签**：`部分成立`（`PARTIALLY SUPPORTED`）
- **统计依据**：Under exact Jacobian-evaluation parity (10 ill-conditioned with median cond(J0)=220336.28, 3 well-conditioned with median cond(J0)=35.8; residual evals also tracked), Levenberg-Marquardt wins 2/3 baselines on ill-conditioned fits and 1/3 on well-conditioned fits.
- **产物文件**：`experiment.py`、`results.json`、`benchmark_plot.png`

## V0–V3 迭代与评审修复记录

- **V0**：与历史 672 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 3 份独立子智能体严格评审。
- **V3**：V3 按 3 名独立评审意见修复 residual/res_and_jac 裁剪对称性、新增 res_evals 追踪、纠正两区间 cond(J0) 倒置（220,336 vs 35.8）、调优 LM 初值 λ=1e-4 并消除 Pure GN 截断；病态胜 2/3（Damped GN 以 24 次残差评估略优于 LM 21 次）、良态胜 1/3，诚实判定「部分成立」。

## 权威参考（≥3）

- [J. Nocedal & S. J. Wright, Numerical Optimization (Springer, 2006), Ch. 10](https://link.springer.com/book/10.1007/978-0-387-40065-5)
- [K. Madsen, H. B. Nielsen & O. Tingleff, Methods for Non-Linear Least Squares Problems (DTU, 2004)](https://www2.imm.dtu.dk/pubdb/edoc/imm3215.pdf)
- [J. J. Moré, The Levenberg-Marquardt Algorithm: Implementation and Theory (1978)](https://link.springer.com/chapter/10.1007/BFb0067700)
