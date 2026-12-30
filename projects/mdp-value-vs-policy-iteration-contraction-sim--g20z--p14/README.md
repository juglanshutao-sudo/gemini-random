# 马尔可夫决策过程 (MDP) 值迭代、Gauss-Seidel VI 与 Howard 策略迭代收缩仿真器

- **槽位 / 批次**: `P14` / `20261230-g20z`
- **分类**: `E` | **探索研发**: `否` | **真实需求**: `否`
- **入口**: `src/mdp_sim.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

在随机滑移 GridWorld MDP 上实现并对比同步值迭代（VI）、原地 Gauss-Seidel 值迭代（GS-VI）与 Howard 精确策略迭代（PI），全程追踪 Bellman 残差与 Banach γ-压缩界。

## 核心机制

严格校验状态转移张量 P 的非负行随机性及 0≤γ<1，为 Howard 策略迭代配备严格改进破平局规则（防止等 Q 值振荡），并输出 converged、bellman_residual 与完整残差序列。

## V2–V3 实测结果与验收结论

V2 单元测试全通：6×6 滑移 GridWorld（γ=0.95）下三算法收敛值函数最大差 <1e-6，迭代次数严格满足 PI < GS-VI < VI，同步值迭代每步残差严格满足 Banach 压缩界 r[k] ≤ γ·r[k-1] + 1e-12，非法 γ 或非行随机转移矩阵安全拒绝。

## V2 独立对抗评审整改摘要

- 新增 size/slip/gamma/tol/max_iter 与转移矩阵行随机性严格校验。
- 补齐 converged、bellman_residual、residuals 历史记录及 Banach γ-压缩界逐代断言测试。

## 参考项目与文献

- https://www.rand.org/pubs/papers/P1066.html
- https://archive.org/details/dynamicprogrammi0000howa/mode/2up
- https://www.wiley.com/en-us/shop/general-introductory-statistics/markov-decision-processes-discrete-stochastic-dynamic-programming-p-9781118625873
- http://incompleteideas.net/book/the-book-2nd.html
