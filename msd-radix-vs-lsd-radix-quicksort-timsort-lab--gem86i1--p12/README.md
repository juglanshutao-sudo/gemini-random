# 自适应 MSD 基数排序 vs 自适应 LSD 基数排序、三路快排与 Timsort 12 种子探索实验室

- **项目编号**：`msd-radix-vs-lsd-radix-quicksort-timsort-lab--gem86i1--p12`（批次 `20270101-gem-86i1` / 槽位 `P12`）
- **分类**：D · 探索研发与对照基准实验室
- **状态**：已完成（V3）｜独立评审数：3
- **入口文件**：`run_experiment.py`

## 简介
在 N=4096、12 种子（df=11, t_crit=2.201）及 MSD/LSD 完全对称的自适应位宽下实测每键原语操作数：均匀 32 位键上 MSD (8.09) 显著优于 LSD (12.00, -32.6%, t=+155.69)、Timsort (11.70) 与三路快排 (40.36)；但在共享高 16 位前缀 0xABCDxxxx (13.94 vs 12.00, t=-62.15) 与小值域 16 位键 (8.03 vs 6.00, t=-63.68) 上 MSD 劣于 LSD。官方结论：有条件成立。

## 探索实验结论（12 独立种子，df=11，t_crit=2.201）
- **官方结论标签**：`有条件成立`
- **实验脚本**：`python3 run_experiment.py`
- **结果数据**：`experiment_results.json`

![基准对比图](benchmark_plot.png)

## V0–V3 迭代摘要
- **V0**：与历史 1,360 项零重叠查重并完成 `lab/coordination` 登记。
- **V1**：核心代码落地与自动化自测/基准验证通过。
- **V2**：完成 3 名独立只读评审。
- **V3**：根据 3 名独立评审（含 Reviewer A 不通过意见）彻底整改：为 MSD 基数排序引入与 LSD 完全对称的自适应起始位宽、以真实带比较计数的 CPython Timsort 替换原 Merge Sort、为三种分布分配独立种子偏移、并将 paired_t > 2.201 纳入结论判定逻辑后重新运行与视觉验收。

## 权威参照（≥ 3 项）
- [Knuth, D. E. (1998) — The Art of Computer Programming, Vol. 3: Sorting and Searching (Section 5.2.5)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [McIlroy, P. M., Bostic, K. & McIlroy, M. D. (1993) — Engineering Radix Sort, Computing Systems 6(1): 5–27](https://www.usenix.org/legacy/publications/compsystems/1993/win_mcilroy.pdf)
- [Peters, T. (2002) — Timsort Description (CPython Objects/listsort.txt)](https://github.com/python/cpython/blob/main/Objects/listsort.txt)
