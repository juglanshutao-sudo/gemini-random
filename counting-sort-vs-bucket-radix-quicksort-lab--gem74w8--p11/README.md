# P11 · Counting Sort vs Bucket / LSD Radix / Quicksort 多值域分布探索实验

- **项目 ID**：`counting-sort-vs-bucket-radix-quicksort-lab--gem74w8--p11`
- **所属批次**：`20270101-gem-74w8`（`gem74w8`）
- **分类**：D · 探索性算法与系统科学基准实验
- **状态**：已完成（V3）
- **独立评审人数**：3 名
- **入口文件**：`experiment.py`
- **官方结论标签**：`有条件成立`

## 项目简介

12 种子（n=12,000, df=11, t_crit=2.201）非比较排序探索实验：在窄值域 R1（K=256: 0.476ms vs 0.857/1.366/7.624ms, t=-24.41/-23.03/-14.14）与偏斜幂律 R2（K=4096: 0.832ms vs 1.363/2.670/8.225ms, t=-21.63/-78.98/-60.99）下 Counting Sort 全面显著胜出；但在稀疏大值域 R3（K=500,000）下因 O(K) 计数表退化反落后于全部 3 基线（12.677ms vs 1.379/3.916/11.203ms, 辅助空间 512k 元素）。官方结论：有条件成立（2/3 工况胜出）。

## 基准实验图表

![Benchmark Plot](./benchmark_plot.png)

## V0–V3 迭代与独立评审记录

1. **V0**：完成历史 1,168 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值验证/12 种子基准实验。
3. **V2（独立评审）**：3 名独立评审员（A/B/C 全部 PASS_WITH_MINOR）：核验 12 种子耗时与配对 t 检验准确、视觉图表清晰；建议在非负整数排序函数中对负数输入抛出 ValueError、将 LSD Radix 辅助空间修正为 base+2n，并动态格式化左图标题。
4. **V3（修复与复验）**：在 counting_sort/bucket_sort/lsd_radix_sort 增加负数输入 ValueError 防护，修正 LSD Radix 辅助空间为 base+2*n，动态生成含 df=11, t_crit=2.201 的图表标题，重跑 12 种子实验并视觉验收 benchmark_plot.png。

## 运行方式

运行 `python3 experiment.py` 复现 12 种子基准实验并生成 `results.json` 与 `benchmark_plot.png`。

## 权威参考资料

- [Cormen, T. H. et al. — Introduction to Algorithms (CLRS, 4th ed.), Ch. 8 Sorting in Linear Time](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
- [Knuth, D. E. — The Art of Computer Programming, Vol. 3: Sorting and Searching](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Sedgewick, R. & Wayne, K. — Algorithms (4th ed.), Radix Sorts](https://algs4.cs.princeton.edu/51radix/)
