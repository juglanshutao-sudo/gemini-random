# Smoothsort 莱昂纳多堆排序 vs Heapsort / Quicksort / NaturalMerge 12 种子探索实验

- **项目编号**: `smoothsort-vs-heapsort-quicksort-timsort-lab--gem68q2--p11`（批次 `20261231-gem-68q2` · 槽位 `P11`）
- **类别**: D · 探索研发与多基线算法实证实验室
- **入口文件**: `experiment.py`
- **探索研发**: 是（官方结论：**成立**）
- **真实需求证据**: 否
- **独立评审人数**: 3 名（真实独立子智能体代码与数据核验）

## 项目简介

在 12 组独立随机种子（100..111，N=2,000）的近有序与随机输入分布上对比 Dijkstra 莱昂纳多堆 Smoothsort 与标准二叉 Heapsort、Quicksort 及 NaturalMerge（归并基线，注：非完整 Timsort）。近有序输入下 Smoothsort 比较次数较 Heapsort 降低 89.09%（4280.92 vs 39235.67，t=-2284.0931），随机输入比较比值 1.3404x <= 1.35（纯 Python 墙钟耗时约 2.0x）。官方结论：成立。

## 实证图表

![Benchmark Plot](benchmark_plot.png)

完整 12 种子原始数据与配对 t 检验（`df=11, t_crit=2.201`）见同目录 `results.json`，复现命令：`python3 experiment.py`。

## V0–V3 迭代与评审记录

- **V0**: 完成历史 1,072 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**: 完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**: 三名独立评审员（A/B/C）评 PASS_WITH_FIXES / PASS：核验全部 12 种子配对 t 检验精确可复现、图表清晰无遮挡，指出 smoothsort() 残留未调用的死代码辅助函数（sift/trinkle/trinkle2）且缺少 n<=1 边界守卫，并建议明确说明 NaturalMerge 基线并非完整 Timsort。
- **V3**: 在 smoothsort() 增加 n<=1 边界守卫并彻底清除死代码辅助函数，在 README 与元数据中明确区分 NaturalMerge 归并基线与完整 Timsort；复跑 12 种子实验确认指标与官方结论（成立）完全一致。

## 权威参考资料

- [Dijkstra, E. W. (1982) — Smoothsort, an Alternative for Sorting in Situ, Science of Computer Programming 1(3), 223–233](https://doi.org/10.1016/0167-6423(82)90016-8)
- [Schwarz, K. (2011) — Smoothsort Demystified (Stanford CS166 Archive)](https://www.keithschwarz.com/smoothsort/)
- [Peters, T. (2002) — Timsort Description (CPython listsort.txt)](https://github.com/python/cpython/blob/main/Objects/listsort.txt)
