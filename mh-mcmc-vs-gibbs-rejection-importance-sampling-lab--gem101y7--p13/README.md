# 二维双峰后验采样（随机游走 MH vs 精确 Gibbs / 独立 MH / SNIS / 拒绝采样）12 种子探索实验

- **项目 ID**：`mh-mcmc-vs-gibbs-rejection-importance-sampling-lab--gem101y7--p13`
- **批次 / 槽位**：`20270102-gem-101y7` / `P13`
- **分类**：D · 探索研发与对照实验
- **入口文件**：`experiment.py`
- **独立评审人数**：3 名
- **官方结论标签**：`已否证`

## 项目简介

12 种子（预算 B=4000）二维双峰高斯混合后验采样对照实验：检验随机游走 MH（σ=0.8）在均值估计精度上优于 SNIS 与拒绝采样的假设。实测 RW-MH 陷入单峰陷阱，|Ê[x]−0| 误差高达 0.6301，显著劣于 SNIS（0.0496）、精确条件 Gibbs（0.0804）与拒绝采样（0.0815，接受率 14.1%）。官方结论：已否证。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,600 项目零重叠核查、真实权威参照调研与规格冻结。
- **V1（核心实现与首轮验证）**：完成可运行源码、单元测试/数值核验或 12 种子对照实验。
- **V2（独立评审）**：完成 3 名独立只读评审，形成缺陷与改进清单。
- **V3（修复与复验）**：综合 3 名独立评审（Reviewer-A/B/C）补齐真正的精确分量条件 Gibbs 采样器，收紧拒绝采样包络 M_env=12→7.0（接近理论上界 6.77），补充 Welch 独立 t 检验、接受率与逐种子数组，维持诚实否证结论“已否证”。

## 权威参照（≥3）

- [Robert, C. P. & Casella, G. (2004): Monte Carlo Statistical Methods (Springer)](https://doi.org/10.1007/978-1-4757-4145-2)
- [Geman, S. & Geman, D. (1984): Stochastic Relaxation, Gibbs Distributions, and Bayesian Restoration (IEEE TPAMI)](https://doi.org/10.1109/TPAMI.1984.4767596)
- [Owen, A. B. (2013): Monte Carlo Theory, Methods and Examples (Ch. 9 Importance Sampling)](https://artowen.su.domains/mc/)
