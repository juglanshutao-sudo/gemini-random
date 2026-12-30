# 探索研发：单源最短路 Dijkstra vs Dial 桶 vs SPFA vs Bellman-Ford 基准实验室 (`dijkstra-vs-bellman-ford-spfa-lab--gem16c1--p12`)

- **批次**：`20261230-gem-16c1` · **槽位**：`P12` · **类别**：`E（探索性算法与基准研究）`
- **当前阶段**：`V3（已完成）` · **独立评审数**：`3`
- **入口文件**：`shortest_path_lab.py`

## 简介

12 种子可复现实验对比二叉堆 Dijkstra、Dial 桶队列、SPFA 与早停 Bellman-Ford 在稀疏随机图与 SPFA 病理性对抗图上的边松弛次数。

## 探索实验结论（官方标签：部分成立）

![Benchmark Plot](benchmark_plot.png)

```json
{
  "h1_sparse_dijkstra_per_E": 1.0,
  "h1_sparse_dial_per_E": 1.0,
  "h1_sparse_spfa_per_E": 1.647,
  "h1_sparse_bf_vs_dijkstra_x": 8.92,
  "h2_adv_spfa_vs_dijkstra_x": 81.29,
  "h2_adv_dijkstra_per_E": 1.0
}
```

## V0—V3 迭代与独立评审记录

- **V2 独立评审发现**：3 名独立评审指出 H1 中早停 Bellman-Ford 在稀疏随机图上实测 8.92× Dijkstra，未达预注册 ≥10× 门槛；H2 对抗图中 SPFA 达 81.29× 远超 ≥3.0×（MAJOR/MINOR）。
- **V3 修复与复验**：保持预注册门槛不动，诚实判定为“部分成立”，并将 self_test() 扩展覆盖对抗图拓扑 4 算法一致性校验。

## 权威参照

- [E. W. Dijkstra (1959) — A Note on Two Problems in Connexion with Graphs (Numerische Mathematik)](https://link.springer.com/article/10.1007/BF01386390)
- [R. B. Dial (1969) — Algorithm 360: Shortest-Path Forest with Topological Ordering (CACM)](https://dl.acm.org/doi/10.1145/363269.363610)
- [CLRS — Introduction to Algorithms (4th ed., Single-Source Shortest Paths)](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
