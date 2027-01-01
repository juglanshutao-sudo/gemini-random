# Symmerge 原地旋转归并排序 vs O(n) 归并/三路快排/堆排序 12 种子探索实验

- **项目 ID**：`wikisort-block-vs-mergesort-quicksort-heapsort-lab--gem104b1--p13`
- **批次 / 槽位**：`20270102-gem-104b1` / `P13`
- **分类**：D · 探索研发与对照实验
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：3
- **官方结论标签**：`有条件成立`
- **基准可视化**：![benchmark_plot](benchmark_plot.png)


## 项目简介

12 种子（n=1,200，三种分布）原地稳定排序时空权衡探索实验：Block-InPlace-MS 在随机 (15276.5 vs HeapSort 20887.6) 与近有序 (4773.4 vs 21763.1) 负载上均显著少于 HeapSort 的键比较次数，且在近有序负载上甚至优于 O(n) MergeSort (9265.5)；但其随机负载元素移动次数 (75612.1) 显著高于 O(n) MergeSort (24704.0)，清晰验证原地旋转的写放大权衡。官方结论：有条件成立。

## V0–V3 迭代与评审修复记录

- **V0**：完成全历史 1,648 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**：完成核心源码、自动化校验脚本与基准实验。
- **V2 独立评审**：3 名独立评审（A/B=PASS，C=MINOR_FIX）：排序正确性与配对 t 检验准确，建议明示 Symmerge 递归调用栈为 O(log n)（堆外辅助数组 O(1)）并修复图表标签与误差线间距。
- **V3 修复与复验**：在文档与 results.json 中明确标注 Symmerge 递归栈 O(log n) 与堆辅助数组 O(1)，将双面板标签锚定于误差线上方并重跑视觉复查确认零重叠。

## 权威参照（≥3）

- [Kim, P.-S. & Kutzner, A. (2004) — Stable Minimum Storage Merging by Symmetric Comparisons (ESA 2004)](https://doi.org/10.1007/978-3-540-30140-0_63)
- [BonzaiThePenguin / WikiSort — Fast and Stable Sort Using O(1) Memory](https://github.com/BonzaiThePenguin/WikiSort)
- [Bentley, J. L. & McIlroy, M. D. (1993) — Engineering a Sort Function (SPE)](https://doi.org/10.1002/spe.4380231105)
