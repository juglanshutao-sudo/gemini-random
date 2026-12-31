# Johnson 全源最短路 vs Floyd-Warshall 与重复 Bellman-Ford 负权图探索实验

- **批次 / 槽位**：`20261231-gem-72u6` / `P15`
- **分类**：D · 探索性算法与系统科学基准实验
- **状态**：已完成（`V3`）
- **独立评审数**：3 名
- **官方结论标签**：`成立`
- **入口文件**：`experiment.py`

## 项目简介

12 种子（20267261–20267272, V=60, d≤0.75, Python heapq, 100% 精确距离矩阵一致）含负权边无负环有向图 APSP 实验：在稀疏 (d=0.08)、中等 (d=0.30) 与较密 (d=0.75) 三档下 Johnson 耗时（2.212 / 5.035 / 8.831 ms）与松弛操作数（17.5k / 68.2k / 168.5k）均显著优于 Floyd-Warshall（8.406 / 12.949 / 14.496 ms, 216k ops）与重复 Bellman-Ford（5.144 / 18.341 / 39.300 ms）。官方结论：成立（限定边界 V=60, d≤0.75, Python heapq）。

## 实测验证结果

python3 experiment.py 12 种子 100% 距离矩阵全等通过，verdict=成立，视觉核查 benchmark_plot.png 清晰无重叠。

## 实验图表

![Benchmark Plot](benchmark_plot.png)

## 独立评审与 V3 修复记录

- **V2 独立评审**：3 名独立评审员（B/C=通过，A=建议修复后通过）：A 指出 apsp_johnson 缺少第 V 轮显式负环检测、results.json 缺 std 与 FloydWarshall_vs_RepeatedBF 检验，图表缺误差棒、共享图例与实验边界标注。
- **V3 修复与复验**：在 apsp_johnson 增补第 V 轮负环检测抛错、补充 std_ms/std_ops 与 FloydWarshall_vs_RepeatedBF 检验、图表加入误差棒/顶部共享图例并在标题与 JSON 中明确 V=60, d≤0.75, Python heapq 边界，重跑 12 种子并视觉验收图表无重叠。

## 参考资料

- [Johnson, D. B. (1977) — Efficient Algorithms for Shortest Paths in Sparse Networks, JACM 24(1)](https://dl.acm.org/doi/10.1145/321992.321993)
- [Floyd, R. W. (1962) — Algorithm 97: Shortest Path, CACM 5(6)](https://dl.acm.org/doi/10.1145/367766.368168)
- [Cormen, T. H. et al. — Introduction to Algorithms (CLRS), Chapter 25: All-Pairs Shortest Paths](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
