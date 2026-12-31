# 差分进化 (DE/rand/1/bin) vs PSO、Nelder-Mead 与随机搜索探索实验

- **项目 ID**：`differential-evolution-vs-pso-nelder-mead-rs-opt-lab--gem52x4--p12`
- **所属批次**：`20261231-gem-52x4`（槽位 `P12`）
- **类别**：D · 探索研发与多基线统计基准实验
- **入口文件**：`experiment.py`
- **独立评审份数**：3（状态：已完成 V3）
- **官方结论**：`已否证`

## 项目概述

在等评估预算（3,000 次函数求值）三工况 × 12 种子上验证标准 DE/rand/1/bin 是否全面领先 PSO、多重启 Nelder-Mead 与随机搜索。官方结论：已否证（DE 仅在三工况稳定优于随机搜索；R1 8D Rastrigin 落后于 PSO 38.03 vs 8.82, t=+20.053；R2 6D Rosenbrock 与 R3 6D Ellipsoid 均显著落后于多重启 Nelder-Mead 与 PSO, t=+5.05..+8.96）。

## V0—V3 迭代与评审修复记录

- **V0**：完成历史 816 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码、单元测试/对照实验与首轮运行验证。
- **V2**：组织 3 名独立只读评审员完成代码、边界条件与统计严谨性审计。
- **V3**：采纳三名独立评审 [MED]/[HIGH] 意见：将受 PYTHONHASHSEED 影响的 hash(m) 替换为确定性种子公式 s*1009+m_idx*97 实现严格跨进程可复现，修正对数坐标图表留白与 <1e-6 标签，重跑 12 种子后确认「已否证」结论稳健。

## 权威参照

- [Storn & Price (1997) — Differential Evolution: A Simple and Efficient Heuristic for Global Optimization, J. Global Optim.](https://doi.org/10.1023/A:1008202821328)
- [Kennedy & Eberhart (1995) — Particle Swarm Optimization, IEEE ICNN](https://doi.org/10.1109/ICNN.1995.488968)
- [Nelder & Mead (1965) — A Simplex Method for Function Minimization, The Computer Journal](https://doi.org/10.1093/comjnl/7.4.308)
