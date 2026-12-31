# 并查集路径压缩+按秩合并 vs 按秩、纯路径压缩与朴素并查集消融探索实验

- **项目 ID**：`dsu-pathcomp-vs-naive-rankonly-bfs-conn-lab--gem55a7--p15`
- **批次号**：`20261231-gem-55a7`（槽位 `P15`）
- **分类**：D · 探索研发与多基线统计基准实验
- **入口文件**：`experiment.py`
- **状态**：已完成（V3，独立评审 3 份）

## 项目摘要

在 3 类 1,200 节点连通性负载 × 12 种子上对 4 种 DSU 消融变体（PC+Rank、PC-Only、Rank-Only、Naive）进行 100% 连通性一致性校验与寻根指针跳数对比。官方结论：部分成立（随机 ER [t=-37.85] 与高频 Find [t=-34.52] 上 PC+Rank 均显著优于 Rank-Only 与 Naive；但在对抗深链 union(perm[i],perm[i+1]) 上按秩合并本身将树高锁定为 1，致 PC+Rank 与 Rank-Only 完全打平 9,573.5 跳 [t=0.0]，H1 全工况显著占优未成立；H2 成立，PC-Only 在高频 Find 中距 PC+Rank 仅差 5.5%）。

## 探索实验官方结论

- **官方结论标签**：`部分成立`
- **复现命令**：`python3 experiment.py`（生成 `results.json` 与 `benchmark_plot.png`）

## V0–V3 迭代记录

- **V0**：完成历史 864 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 3 名独立只读评审员代码与结果审查。
- **V3**：采纳独立评审员 A/B/C 意见：在 results.json 顶层新增 h2_pc_only_competitive 布尔字段与 metric_note（诚实披露 hops 仅统计寻根指针遍历不含二次压缩回写，以及 4 基线均为 DSU 内部消融变体而非 BFS）、为 paired_t_df11 增加零方差 deterministic 标记并复跑复验。

## 权威参照（≥ 3 项）

- [Tarjan, R. E. (1975) — Efficiency of a Good But Not Linear Set Union Algorithm, Journal of the ACM 22(2)](https://doi.org/10.1145/321879.321884)
- [Tarjan, R. E. & van Leeuwen, J. (1984) — Worst-Case Analysis of Set Union Algorithms, Journal of the ACM 31(2)](https://doi.org/10.1145/62.2160)
- [Cormen, T. H. et al. (2022) — Introduction to Algorithms (4th ed.), Ch. 19 Data Structures for Disjoint Sets](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
