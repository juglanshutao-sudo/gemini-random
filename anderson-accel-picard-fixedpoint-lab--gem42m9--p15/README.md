# Anderson 加速 (m=5) vs Picard / 阻尼 Picard / Steffensen 真实刚性不动点 12 种子实验室

- **项目编号**：`anderson-accel-picard-fixedpoint-lab--gem42m9--p15`（批次 `20261231-gem-42m9` / 槽位 `P15`）
- **分类**：`D` — 探索研发与对照基准实验室
- **入口文件**：`experiment.py`
- **探索研发**：是（3 名独立评审）
- **真实需求证据**：否
- **官方科学结论**：`部分成立`

## 项目简介

在 n=250 且实测真实雅可比谱半径 ρ(J)≈0.9713(刚性)/0.8362(中等) 的非线性映射上采用完全对称的等壁钟预算（移除不对称早停）：Anderson_m5 显著击败发散的 Diag_Steffensen (t=-9.598/-37.7129)，但在稠密 BLAS 单步极廉价场景下仍慢于多执行 ~4× 步数的 Plain/Damped Picard。官方结论：部分成立。

## V0–V3 迭代与评审修复记录

- **V0**：历史全库 656 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成可运行实现、单元测试/数值验证与基准实验。
- **V2**：接受 3 名独立只读子智能体评审。
- **V3**：响应三名评审 CRITICAL 意见：重构真实高谱半径映射（显式验证 ρ(J)≈0.9713，n=250）、彻底移除不对称早停并消除地板截断，基于公平对称统计将结论更新为「部分成立」。

## 实验结果图表

![Benchmark Plot](benchmark_plot.png)


## 权威参考资料

- [Walker & Ni (2011) — Anderson Acceleration for Fixed-Point Iterations, SIAM J. Numer. Anal.](https://epubs.siam.org/doi/10.1137/10078356X)
- [Anderson, D. G. (1965) — Iterative Procedures for Nonlinear Integral Equations, JACM 12(4)](https://dl.acm.org/doi/10.1145/321296.321305)
- [Kelley, C. T. (2018) — Numerical Methods for Nonlinear Equations](https://epubs.siam.org/doi/book/10.1137/1.9781611970944)
