# Bidirectional BFS vs BFS / A* / Dijkstra 60×60 网格最短路 12 种子探索实验

- **项目 ID**：`bidirectional-bfs-vs-bfs-astar-dijkstra-grid-lab--gem63j6--p12`
- **所属批次**：`20261231-gem-63j6`（槽位 `P12`）
- **类别**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **独立评审人数**：3
- **官方实验结论**：`部分成立`

## 项目简介

在 60×60 四连通无权网格与 3 种障碍密度（5% / 22% / 33%）下采用 12 种子对比 Bidirectional BFS、BFS、A*(Manhattan) 与 Dijkstra 的节点扩展数与耗时（100% 路径最优性一致）。BiBFS 较 BFS 显著减少扩展 4.1% / 15.2% / 33.0%（t=-37.84 / -22.89 / -16.11, p<0.05），但与 A* 的扩展比值反而从 1.01× 扩大至 1.71×（注：A* 采用 (f, g) 堆序，高密度下启发式剪枝优势放大）。官方结论：部分成立。

## 实验可视化

![基准实验图表](./benchmark_plot.png)

## V0–V3 迭代与评审记录

- **V0**：完成历史 992 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证与首轮自检。
- **V2**：3 名独立评审员（A/B/C）全部评 APPROVE：逐比特复现 12 种子扩展数、耗时与配对 t 检验，视觉确认 3 面板图表清晰无重叠，肯定对第二子假设被反驳后诚实定性“部分成立”。
- **V3**：在 README 与元数据中补充 A* (f, g) 平局打破策略与纯 Python 队列墙钟开销说明，完成合规校验。

## 参考资料

- [Pohl, I. (1971) — Bi-directional Search, Machine Intelligence 6:127–140](https://cdn.aaai.org/Symposia/Fall/1992/FS-92-02/FS92-02-017.pdf)
- [Hart, P. E., Nilsson, N. J., & Raphael, B. (1968) — A Formal Basis for the Heuristic Determination of Minimum Cost Paths (A*), IEEE TSSC 4(2):100–107](https://ieeexplore.ieee.org/document/4082128)
- [Dijkstra, E. W. (1959) — A Note on Two Problems in Connexion with Graphs, Numerische Mathematik 1:269–271](https://link.springer.com/article/10.1007/BF01386390)
