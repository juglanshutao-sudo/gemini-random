# 混合排序算法：Introsort vs Lomuto Quicksort、Heapsort 与 MergeSort 12 种子探索实验

- **项目 ID**：`introsort-vs-quicksort-heapsort-mergesort-lab--gem59e2--p12`
- **所属批次**：`20261231-gem-59e2`（P12）
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **阶段状态**：`V3`（已完成）

## 简介与实测结果

在 12 种子（N=1,200）3 类输入分布上对比 Introsort、Lomuto Quicksort、Heapsort 与 MergeSort 的键比较次数。实测 MergeSort 在全部 3 个分布比较次数最少（10778.6 / 5938.6 / 8393.4，以 O(n) 额外空间换取），而原地 O(log n) 空间的 Introsort 在近有序（10,010.4 vs Lomuto 699,314.0）与逆序微扰（11,663.8 vs Lomuto 124,221.7）彻底规避了退化且 3/3 显著优于 Heapsort。官方结论：部分成立。

## 探索研发结论

- **官方结论标签**：`部分成立`
- **独立评审人数**：3 名（A/B/C 全部独立复现与图表验收）
- **基准对比图表**：见同目录 `benchmark_plot.png` 与 `results.json`

## 迭代记录（V0–V3）

- **V0**：完成历史 928 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）评定 PASS / PASS_WITH_FIXES：逐比特复现 12 种子统计并认可“部分成立”诚实结论，建议修正 `adversarial_sorted_noise` 注释并在 `results.json` 中显式注明 MergeSort 的 O(n) 辅助空间代价。
- **V3**：修正逆序微扰注释并在 `results.json` 写入 `space_complexity_note`，重跑 12 种子实验并复验所有排序正确性断言与统计结果完全一致。

## 权威参照（≥ 3 项）

- [Musser, D. R. (1997) — Introspective Sorting and Selection Algorithms, Software: Practice and Experience 27(8)](https://onlinelibrary.wiley.com/doi/10.1002/(SICI)1097-024X(199708)27:8%3C983::AID-SPE117%3E3.0.CO;2-%23)
- [Hoare, C. A. R. (1962) — Quicksort, The Computer Journal 5(1)](https://academic.oup.com/comjnl/article/5/1/10/395338)
- [Cormen, T. H. et al. (2022) — Introduction to Algorithms (4th ed.), MIT Press](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
