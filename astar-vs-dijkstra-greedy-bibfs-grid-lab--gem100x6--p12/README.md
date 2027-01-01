# A* vs Dijkstra / Greedy Best-First / Bidirectional BFS 40×40 网格寻路 12 种子探索实验

- **项目编号**：`astar-vs-dijkstra-greedy-bibfs-grid-lab--gem100x6--p12`
- **所属批次**：`20270102-gem-100x6`（槽位 `P12`，类别 `D · 探索研发与对照实验`）
- **入口文件**：`experiment.py`
- **独立评审人数**：3 名（已完成 V0—V3 迭代闭环）
- **官方实验结论**：`已否证`

## 项目简介

12 种子 40×40 网格三地形（稀疏障碍/随机迷宫/凹型 U 陷阱）对照实验：预设“A* 在稀疏与迷宫均降幅 ≥40% 且 BiBFS 在 U 型陷阱击败 A*”假说，实测稀疏障碍 A* 降幅仅 28.03%（1013 vs 1408，<40% 门槛），且 U 型陷阱中 BiBFS 扩展 1270.67 节点仍多于 A* 1187.58（False）。诚实判定官方结论：已否证。

## V0—V3 迭代记录

- **V0**：完成全历史 1,584 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行自动化测试/12 种子基准实验。
- **V2**：组织 3 名独立只读子智能体完成代码、安全与实验统计评审。
- **V3**：综合 3 名独立评审（Reviewer-A/B/C，其中 C 判定 PASS）修复 benchmark_plot.png 每柱独立 sd 标签偏移并重跑复验，图表视觉清洁无重叠。

## 权威参照

- [Hart, P. E., Nilsson, N. J., & Raphael, B. (1968): A Formal Basis for the Heuristic Determination of Minimum Cost Paths](https://doi.org/10.1109/TSSC.1968.300136)
- [Dijkstra, E. W. (1959): A Note on Two Problems in Connexion with Graphs](https://doi.org/10.1007/BF01386390)
- [Pohl, I. (1971): Bi-directional Search (Machine Intelligence 6)](https://www.cs.ox.ac.uk/)
