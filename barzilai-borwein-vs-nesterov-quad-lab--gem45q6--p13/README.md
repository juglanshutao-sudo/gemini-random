# Barzilai-Borwein（BB1）谱梯度 vs Nesterov AGD、PR 共轭梯度与最速下降探索实验

- **项目编号**：`barzilai-borwein-vs-nesterov-quad-lab--gem45q6--p13`（Batch `20261231-gem-45q6` / `P13`）
- **分类**：D — 探索性数值算法对比研发（多基线+12种子+配对t检验）
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3，独立评审数：3）

## 项目简介

在 60 维强凸二次型 25 步（~26 次矩阵向量乘）同预算下，对比无参 BB1 谱梯度法、已知 (L,μ) 的 Nesterov AGD、Polak-Ribière+ 共轭梯度与精确线搜索最速下降在谱聚集与分散病态两类区间上的 12 种子收敛精度。

## 探索实验官方结论

- **官方结论标签**：`部分成立`（`PARTIALLY SUPPORTED`）
- **统计依据**：At 25-iteration (~26-matvec) parity on 60D strongly convex quadratics, parameter-free BB1 wins 2/3 baselines on clustered moderate-kappa quadratics (beating Nesterov & SD, losing to exact-step PR-CG) and 1/3 on spread ill-conditioned quadratics.
- **产物文件**：`experiment.py`、`results.json`、`benchmark_plot.png`

## V0–V3 迭代与评审修复记录

- **V0**：与历史 704 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 3 份独立子智能体严格评审。
- **V3**：V3 按 3 名独立评审意见在 PR-CG 与 SD 中改用递推梯度更新（g_new = g + alpha*Ad）实现严格 1 matvec/iter 对齐并在 results.json 中披露精确 matvec 计数与 BB1 非单调方差风险；谱聚集区间胜 2/3（胜 Nesterov t=-9.41 与 SD t=-13.98，负于 PR-CG），分散病态区间胜 1/3，0/12 截断，结论为「部分成立」。

## 权威参考（≥3）

- [J. Barzilai & J. M. Borwein, Two-Point Step Size Gradient Methods (IMA J. Numer. Anal., 1988)](https://academic.oup.com/imajna/article/8/1/141/709391)
- [Y. Nesterov, Lectures on Convex Optimization (Springer, 2018)](https://link.springer.com/book/10.1007/978-3-319-91578-4)
- [J. Nocedal & S. J. Wright, Numerical Optimization (2nd ed., Springer, 2006)](https://link.springer.com/book/10.1007/978-0-387-40065-5)
