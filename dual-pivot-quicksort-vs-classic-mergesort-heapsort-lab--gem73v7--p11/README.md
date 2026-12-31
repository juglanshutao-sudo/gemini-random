# Yaroslavskiy 双轴快排 vs 单轴快排 / 归并 / 堆排多分布比较计数探索实验

- **项目 ID**：`dual-pivot-quicksort-vs-classic-mergesort-heapsort-lab--gem73v7--p11`
- **批次 / 槽位**：`20261231-gem-73v7` / `P11`
- **分类**：D · 探索性算法与系统科学基准实验
- **入口文件**：`experiment.py`
- **独立评审人数**：3 名
- **官方实验结论**：`有条件成立`

## 项目简介与实测结果

12 种子（7301–7312, N=4000, 100% 排序正确性断言）探索实验：在 uniform_random（54.8k vs 65.1k, t=-14.821）与 few_unique_organpipe（23.3k vs 55.3k, t=-17.927）下 DualPivotQS 显著少于单轴快排，但在 nearly_sorted 下受端点选轴退化影响反而显著更差（243.5k vs 54.3k, t=+6.867）。官方结论：有条件成立（2/3 工况胜出）。

## 基准对比图表

![Benchmark Plot](benchmark_plot.png)

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,152 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C 全部 PASS）：核验 12 种子比较计数与配对 t 检验准确、图表清晰无遮挡；评审员补充方法学说明：单轴基线采用三数取中而双轴采用端点选轴，且 few_unique_organpipe 实为 5 键均匀随机分布。
- **V3**：在 README 与元数据中如实记录评审员关于选轴不对称性与分布命名的全部方法学边界说明，完成归档。

## 权威参照（≥ 3 项）

- [Yaroslavskiy, V. (2009) — Dual-Pivot Quicksort Algorithm (OpenJDK)](https://codeblab.com/wp-content/uploads/2009/09/DualPivotQuicksort.pdf)
- [Wild, S. & Nebel, M. E. (2012) — Average Case Analysis of Java 7's Dual Pivot Quicksort, ESA 2012](https://arxiv.org/abs/1310.7409)
- [Sedgewick, R. & Wayne, K. — Algorithms (4th ed.), Quicksort & Mergesort](https://algs4.cs.princeton.edu/23quicksort/)
