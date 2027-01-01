# Jump Point Search (JPS) vs 八方向 Octile A* 与 Dijkstra 网格寻路对照实验

- **项目编号**：`jps-jump-point-vs-astar-dijkstra-grid-lab--gem89l4--p12`（Batch `20270101-gem-89l4` / 槽位 `P12`）
- **类别**：D — 探索研发与对照基准实验室
- **当前阶段**：`V3`（已完成，独立评审：3 名）
- **入口文件**：`experiment.py`

## 概述
12 种子 48×48 八连通禁止切角网格寻路对照实验（全部可行实例严格校验最优路径代价一致，df=11, t_crit=2.201）：在 i.i.d. 随机障碍与保守前向强制邻居剪枝条件下，JPS 虽显著减少节点扩展（10% 稀疏图 274.037 vs A* 336.071，-18.46%，t=24.23；30% 稠密图 629.933 vs 745.725，-15.53%，t=29.75），但未达到预设 ≥50% 扩展削减门槛，且因 Python 递归跳跃扫描开销导致墙钟耗时显著慢于 A*（稀疏 2.346 vs 0.933 ms，t=-27.59；稠密 2.409 vs 1.71 ms，t=-21.13）。官方结论：已否证。

## 探索研发结论与图表
- **官方结论标签**：`已否证`
- **实验方法**：12 独立随机种子（`101..112`），双侧配对 t 检验（`df=11, t_crit=2.201`），完整原始聚合数据见 `results.json`。
- **对比图表**：见同目录 `benchmark_plot.png`（已通过视觉核验，无文字重叠或截断）。

## 迭代记录（V0 → V3）
- **V0**：完成历史 1,408 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成核心实现与可复现验证脚本运行。
- **V2**：组织 3 名独立只读子智能体评审。
- **V3**：根据 3 名独立评审意见，增加 solved > 0 断言防护，补充稠密图扩展数配对 t 检验与可行样本总数持久化，并在结论中诚实披露 i.i.d. 随机散点障碍与保守剪枝对 JPS 跳步长度的限制。

## 参考资料
- [Harabor, D. & Grastien, A. (2011) — Online Graph Pruning for Pathfinding on Grid Maps, AAAI 2011: 1114-1119](https://ojs.aaai.org/index.php/AAAI/article/view/7994)
- [Harabor, D. & Grastien, A. (2014) — Improving Jump Point Search, ICAPS 2014: 128-135](https://ojs.aaai.org/index.php/ICAPS/article/view/13634)
- [Hart, P. E., Nilsson, N. J. & Raphael, B. (1968) — A Formal Basis for the Heuristic Determination of Minimum Cost Paths, IEEE TSSC 4(2): 100-107](https://doi.org/10.1109/TSSC.1968.300136)
