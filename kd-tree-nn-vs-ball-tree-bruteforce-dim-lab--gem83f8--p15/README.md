# KD-Tree vs Ball-Tree vs 暴力扫描高维最近邻维度灾难探索评测

- **批次 / 槽位**：`20270101-gem-83f8` / `P15`
- **分类**：Cat D | **探索项目**：是 | **真实需求证据**：否 | **独立评审**：3 名
- **入口文件**：`experiment.py / results.json / benchmark_plot.png`
- **当前状态**：已完成（V0 → V3 全周期闭环）

## 项目简介

12 种子（N=1200, Q=40, d∈{2,6,12,20}）精确最近邻搜索维度灾难探索评测，官方结论「有条件成立」：V3 消除 Ball-Tree 叶节点冗余 sqrt 后，低维 d=2 下 Ball-Tree (0.556 ms, 14.699×) 与 KD-Tree (0.702 ms, 11.646×) 均大幅领先暴力扫描 (8.173 ms)；但在 d=12 时剪枝崩塌（访问率 93.8%/92.6%），d=20 时两者均退化至 100.0% 全量访问并显著慢于暴力扫描（0.817× / 0.646×）。

## 探索实验结论（官方标签：有条件成立）

- 详细 12 种子统计数据见 `results.json`（配对双侧 $t$ 检验，$df=11, t_{crit}=2.201$）。
- 基准对比图：

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心算法/交互界面/安全规则集并完成首轮自动化自测与基准实验。
- **V2**：组织 3 名独立评审员开展代码、实验与安全审查。
- **V3**：三名独立评审（Reviewer-A/B/C）检出 query_ball 叶循环多余 math.sqrt 造成不公平耗时、build_ball 空列表越界及缺少 Ball-Tree 配对检验 → V3 改为叶内平方距离 d2 比较、增加空输入守卫、补齐 Ball-Tree 与 KD-Tree 全部配对 t 检验及误差棒双子图，d=2 下 Ball-Tree 反而显著超越 KD-Tree（t=10.535），官方结论「有条件成立」。

## 参考资料

- [Bentley (1975) — Multidimensional Binary Search Trees Used for Associative Searching (CACM)](https://dl.acm.org/doi/10.1145/361002.361007)
- [Omohundro (1989) — Five Balltree Construction Algorithms (ICSI Technical Report)](https://www.icsi.berkeley.edu/icsi/node/2161)
- [Beyer et al. (1999) — When Is 'Nearest Neighbor' Meaningful? (ICDT)](https://link.springer.com/chapter/10.1007/3-540-49257-7_15)
