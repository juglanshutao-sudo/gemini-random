# PDQSort vs Introsort / Heapsort / Mergesort 退化模式排序对比实验室

- **项目编号**：`pdqsort-vs-introsort-heapsort-mergesort-bench-lab--gem90m5--p15`（批次 `20270101-gem-90m5` · 槽位 `P15`）
- **分类**：D · 探索性算法与系统基准实验
- **配额标签**：探索研发（官方结论：**成立**）
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3，独立评审 3 次）

## 简介

12 种子精确比较计数与 3 次中位数耗时基准（N=3,000×4 种输入分布）：忠实实现 Orson Peters 2-way partition_right + partition_left 的 PDQSort 在 Random 上与 Introsort 比较次数持平（39.2k vs 39.2k，显著低于 Heapsort 60.3k，t=-98.54）；在 NearlySorted 上以 25.3k 显著少于 Introsort 28.7k（t=-8.08）；在 PipeOrgan（48.6k vs 83.4k）与 ManyDups(16)（16.2k / 1.35 ms vs Introsort 29.8k / 2.50 ms，t=-2.55）上全面领先，官方结论：成立。

## 实证结果与图表

- 官方结论：**成立**（12 种子配对 $t$ 检验，df=11，$|t_{crit}|=2.201$）
- 原始数据：`results.json`
- 可视化图表：`benchmark_plot.png`

## 迭代与独立评审修复（V0 → V3）

- **V0**：去重立项、收集 ≥3 个真实权威参照并确定验证指标。
- **V1**：实现完整程序/实验脚本并运行初始测试与基准采集。
- **V2**：完成 3 份独立评审核查。
- **V3**：根据 3 名独立评审将无条件 3-way 荷兰国旗划分重构为忠实 Orson Peters 的 2-way partition_right + 重复键专用 partition_left，修复 partial_insertion_sort 重复计数并引入预热+3 次中位数计时；重构后 Random 比较数从 65.9k 降至 39.2k、NearlySorted 成功触发部分插入排序，结论由「部分成立」诚实提升为「成立」。

## 权威参照

- [O. Peters, Pattern-defeating Quicksort (pdqsort, 2021)](https://arxiv.org/abs/2106.05123)
- [D. R. Musser, Introspective Sorting and Selection Algorithms (SPE 1997)](https://onlinelibrary.wiley.com/doi/10.1002/(SICI)1097-024X(199708)27:8<983::AID-SPE117>3.0.CO;2-%23)
- [Rust Standard Library / Go slices.Sort — pdqsort Adoption](https://pkg.go.dev/slices#Sort)
