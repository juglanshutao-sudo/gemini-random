# Sobol 拟蒙特卡洛（QMC）vs Halton、LHS 与伪随机 MC 积分探索实验

- **项目编号**：`sobol-qmc-vs-halton-mc-integration-lab--gem46r7--p12`（批次 `20261231-gem-46r7` · 槽位 `P12`）
- **分类**：D · 探索性数值算法对比研发（多基线+12种子+配对t检验）
- **状态**：已完成（V0–V3，独立评审 3 份）
- **入口文件**：`experiment.py`
- **官方实验结论**：**`有条件成立`**

## 项目概述

在 N=512 样本预算下，通过 12 种子对比 Owen 扰动 Sobol、扰动 Halton、LHS 与伪随机 MC 在 6D 光滑积函数与全 12D 间断阶跃函数上的积分误差（0/12 截断）。

## V3 独立评审修复记录

V3 按评审修复 12D 间断测试函数激活全部 12 维坐标（有效维度=12），结论保持有条件成立（smooth_6d 3/3, discontinuous_12d 2/3，负于 Halton）。

## 权威参照（References）

- [A. B. Owen, Randomly Permuted (t,m,s)-Nets and (t,s)-Sequences (Springer, 1995)](https://link.springer.com/chapter/10.1007/978-1-4612-2552-2_19)
- [P. L'Ecuyer, Randomized Quasi-Monte Carlo: An Introduction for Practitioners (MCQMC, 2018)](https://link.springer.com/chapter/10.1007/978-3-319-91436-7_2)
- [SciPy Documentation: scipy.stats.qmc.Sobol](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.qmc.Sobol.html)
