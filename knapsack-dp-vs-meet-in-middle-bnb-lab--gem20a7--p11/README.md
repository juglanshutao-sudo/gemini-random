# 探索研发：0/1 背包精确求解器 1D-DP vs 折半搜索 (MITM) vs 分支定界 (B&B) 跨机制基准实验室

- **项目编号**：`knapsack-dp-vs-meet-in-middle-bnb-lab--gem20a7--p11`（Batch `20261230-gem-20a7` / `P11`）
- **类别**：`E` — 探索性算法与基准研究
- **入口文件**：`knapsack_bench_lab.py`
- **当前状态**：`已完成`（`V3`）

## 简介

12 种子可复现实验在无相关小容量、无相关大容量（W~101k）与强相关困难实例（v=w+2000）三类机制下对比 1D-DP、Pareto 剪枝折半搜索（MITM）与 Dantzig LP 上界分支定界（B&B）的精确求解性能与节点爆炸边界。

## 探索研发结论

- **官方结论标签**：`部分成立`
- **独立评审数量**：3 名独立只读评审员完成 V2 审计并在 V3 复验
- **实验产物**：`results.json` 与 `benchmark_plot.png`（已视觉核验）

## 迭代记录（V0–V3）

- **V0**：完成历史 304 项目程序化零重叠查重并在 `lab/coordination` 登记立项。
- **V1**：完成核心功能实现、单元测试 / 数值验证脚本与首轮基准图表生成。
- **V2**：3 名独立评审确认算法精确性与部分成立结论诚实无误，同时指出 1 个 MAJOR 缺陷（solve_bnb 遇 w==0 抛出 ZeroDivisionError）、summary 缺失 IQR 离散度统计及遗留未调用的死函数 generate_instance()。
- **V3**：修复 w==0 零重量物品处理、清除死代码、在 summary 补齐全部 IQR 统计并重跑 12 种子基准与视觉复核图表：H1 通过（无相关大容量 B&B 0.095ms 较 MITM 5.072ms 快 53.4×，1D-DP 134.98ms）；H2 未通过（n=26 强相关实例 B&B 节点增 21× 至 1,679 但 0.468ms 仍快于 MITM 5.651ms），官方结论维持「部分成立」。

## 参考资料

- [Horowitz & Sahni (1974) — Computing Partitions with Applications to the Knapsack Problem (JACM)](https://dl.acm.org/doi/10.1145/321812.321823)
- [David Pisinger (2005) — Where are the hard knapsack problems? (Computers & OR)](https://www.sciencedirect.com/science/article/pii/S030505480400036X)
- [Kellerer, Pferschy & Pisinger (2004) — Knapsack Problems](https://link.springer.com/book/10.1007/978-3-540-24777-7)
