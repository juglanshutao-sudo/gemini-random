# Wegener 自底向上堆排序 vs Floyd 标准堆排序 / 归并排序 / Ciura 希尔排序 12 种子探索实验

- **项目 ID**: `bottom-up-heap-vs-floyd-standard-mergesort-lab--gem111i8--p13`
- **所属批次**: `20270102-gem-111i8`（槽位 `P13`，类别 `D · 探索研发与对照实验`）
- **入口文件**: `experiment.py`
- **当前状态**: `已完成（V3）`｜**独立评审**: `3 名`
- **官方实验结论**: **有条件成立**

## 项目简介

12 种子确定性比较计数与排序正确性对照实验（N=2,000, df=11, t_crit=2.201）：自底向上堆排序在随机排列（22,636.6 vs 37,702.5, -39.96%, t=-1004.75）、近乎有序（22,789.2 vs 39,178.2, -41.83%, t=-2829.67）与逆序输入（23,425.2 vs 36,099.8, -35.11%, t=-1559.34）上均大幅削减标准堆排序 35%–42% 比较次数，且保持 O(1) 原地空间；但在随机与近乎有序场景下总比较次数仍高于 O(N) 辅助空间的自底向上归并排序（19,442.1, t=+314.20）。官方结论：有条件成立。

## 复现与基准可视化

运行 `python3 experiment.py` 可在 12 个固定随机种子上完整复现 `results.json` 与 `benchmark_plot.png`。

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与独立评审记录

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 3 名独立评审（A/B/C）全票给出 PASS：12 种子比较次数、配对 t 检验、排序不变式与图表布局全部验证无误。
- **V3**: 保持代码与结果一致，复跑 12 种子确认结论维持「有条件成立」。

## 权威参照（≥ 3 条）

- [Wegener, I. (1993) — BOTTOM-UP-HEAPSORT, a new variant of HEAPSORT beating, on an average, QUICKSORT (if n is not very small) (Theoretical Computer Science, 118(1), 81–98)](https://doi.org/10.1016/0304-3975(93)90364-Y)
- [Floyd, R. W. (1964) — Algorithm 245: Treesort 3 (Communications of the ACM, 7(12), 701)](https://doi.org/10.1145/355588.365103)
- [Ciura, M. (2001) — Best Increments for the Average Case of Shellsort (FCT 2001, LNCS 2138)](https://doi.org/10.1007/3-540-44669-9_12)
