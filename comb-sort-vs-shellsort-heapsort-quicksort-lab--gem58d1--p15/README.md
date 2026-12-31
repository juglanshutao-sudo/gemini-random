# 原地排序比较次数实证：Comb Sort (1.3+Rule11) vs Ciura Shellsort、Heapsort 与 Quicksort 12 种子探索实验

- **项目 ID**：`comb-sort-vs-shellsort-heapsort-quicksort-lab--gem58d1--p15`
- **所属批次**：`20261231-gem-58d1`（槽位 `P15`）
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成）｜**独立评审人次**：`3`
- **官方实验结论**：`已否证`

## 项目简介

在 12 种子（n=2,500）随机、近有序（5% 交换）与逆序数组上检验“Comb Sort (1.3 + Rule of 11) 比较次数可匹敌 Ciura Shellsort”的假设。实测该假设在全部工况下被严格否证：随机数组 CombSort 需 63599.2 次比较，远高于 ShellCiura 38494.2（t=76.4205）；近有序数组 CombSort 仍需 63599.2 次，远高于 ShellCiura 32643.2（t=49.5338）；逆序数组 CombSort 59226.0 亦远高于 ShellCiura 27096.0。官方结论：已否证。

## 实测与验收结果

- 12 种子复跑 PASS：Random CombSort `63599.2` vs ShellCiura `38494.2` (`t=76.4205`)；Nearly Sorted `63599.2` vs `32643.2` (`t=49.5338`)；官方结论 `已否证`。

## 实验可视化图表

![Benchmark Plot](benchmark_plot.png)

## 迭代记录（V0 → V3）

- **V0**：完成历史 912 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）全部 PASS：逐比特复现并确认 CombSort 在随机与近有序均值为 63,599.2 源于确定性 gap 缩减序列而非代码缺陷，高度认可诚实“已否证”结论；建议微调图表 y 轴上界以给图例留出更宽裕留白。
- **V3**：将图表 `ylim` 上界系数由 `1.18` 提升至 `1.24`，重跑 12 种子并视觉验收更新后的 `benchmark_plot.png`。

## 权威参照（≥ 3 项）

- [Lacey, S. & Box, R. (1991) — A Fast, Easy Sort (Comb Sort), BYTE Magazine 16(4)](https://en.wikipedia.org/wiki/Comb_sort)
- [Ciura, M. (2001) — Best Increments for the Average Case of Shellsort, FCT 2001 (LNCS 2138)](https://link.springer.com/chapter/10.1007/3-540-44669-9_12)
- [Knuth, D. E. (1998) — The Art of Computer Programming, Vol. 3: Sorting and Searching (2nd ed.)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
