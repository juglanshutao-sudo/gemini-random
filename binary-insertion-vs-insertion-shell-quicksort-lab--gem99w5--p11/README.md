# Binary Insertion Sort vs Standard Insertion, Shell (Ciura) & Quicksort 12 种子对照实验

- **项目 ID**：`binary-insertion-vs-insertion-shell-quicksort-lab--gem99w5--p11`
- **批次 / 槽位**：`20270102-gem-99w5` / `P11`
- **类别**：D（探索研发与对照实验）
- **入口文件**：`experiment.py`
- **配额属性**：探索研发=是 · 真实需求证据=否 · 独立评审=3 人次
- **官方结论**：`部分成立`
- **当前状态**：`已完成 (V3)`

## 简介

12 种子（9901–9912，n=400）排序操作数对照实验：Binary Insertion 在随机数组上将比较次数压低 92.8%（2913 vs 40361），但移位次数与普通插入完全一致（39968），总操作数仍远高于 Shell（6434）与 Quicksort（6729）；在近乎有序数组上比较数亦更少（2885 vs 5673）。官方结论：部分成立。

## V3 评审修复与验证记录

应用三名独立评审（Reviewer-A/B/C）修复：修正 `key_finding` 在 `nearly_sorted` 工况下动态输出 `FEWER`（2885.2 vs 5673.3, t=-13.3363）并将柱顶标签改为 `round(c+sh)` 精确取整；12 种子全量复验并视觉验收 `benchmark_plot.png`。

## 基准图表

![Benchmark Plot](benchmark_plot.png)

## 真实权威参照

- [Knuth (1998): The Art of Computer Programming, Vol. 3 — Sorting and Searching (Binary Insertion)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Ciura (2001): Best Increments for the Average Case of Shellsort](https://doi.org/10.1007/3-540-44669-9_12)
- [Sedgewick (1978): Implementing Quicksort Programs (CACM)](https://doi.org/10.1145/359619.359631)
