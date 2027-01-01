# Tarjan 单遍 vs Kosaraju 双遍 vs Gabow 路径强连通分量 (SCC) 探索评测

- **批次 / 槽位**：`20270101-gem-83f8` / `P11`
- **分类**：Cat D | **探索项目**：是 | **真实需求证据**：否 | **独立评审**：3 名
- **入口文件**：`experiment.py / results.json / benchmark_plot.png`
- **当前状态**：已完成（V0 → V3 全周期闭环）

## 项目简介

12 种子（N=4000，平均出度 2/5/12，随机顺序+中位数3次重复）可复现强连通分量算法多基线对照实验，官方结论「成立」：迭代 Tarjan 避免图转置与二次遍历，在稀疏 (deg=2, 1.349×, t=4.873)、中等 (deg=5, 1.241×, t=25.531) 及稠密图 (deg=12, 1.349×, t=12.186) 全部显著快于 Kosaraju（≥1.15× 阈值全通过），与同为单遍的 Gabow 性能接近。

## 探索实验结论（官方标签：成立）

- 详细 12 种子统计数据见 `results.json`（配对双侧 $t$ 检验，$df=11, t_{crit}=2.201$）。
- 基准对比图：

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心算法/交互界面/安全规则集并完成首轮自动化自测与基准实验。
- **V2**：组织 3 名独立评审员开展代码、实验与安全审查。
- **V3**：三名独立评审（Reviewer-A/B/C）检出固定执行顺序与单次计时导致 dense_d12 方差偏大 → V3 增加预热、每轮随机打乱算法顺序、3 次重复取中位数及误差棒绘图，全三档稠密度稳定通过显著性检验（t=4.873 / 25.531 / 12.186 > 2.201），官方结论「成立」，图表视觉复检清晰无重叠。

## 参考资料

- [Tarjan (1972) — Depth-First Search and Linear Graph Algorithms (SIAM J. Comput.)](https://epubs.siam.org/doi/10.1137/0201010)
- [Gabow (2000) — Path-Based Depth-First Search for Strong and Biconnected Components (IPL)](https://www.sciencedirect.com/science/article/pii/S002001900000051X)
- [Sharir (1981) — A Strong-Connectivity Algorithm and Its Applications in Data Flow Analysis](https://www.sciencedirect.com/science/article/pii/0898122181900080)
