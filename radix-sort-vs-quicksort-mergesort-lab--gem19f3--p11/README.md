# 探索研发：32 位整数排序 LSD Radix Sort vs 3-Way Quicksort vs Merge Sort vs Heap Sort 基准实验室

- **项目 ID**：`radix-sort-vs-quicksort-mergesort-lab--gem19f3--p11`
- **所属批次**：`20261230-gem-19f3`（槽位 `P11`）
- **类别**：`E` — 探索性算法与基准研究
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`3`
- **探索研发官方结论**：**`部分成立`**

## 项目简介

12 种子可复现实验对比 32 位无符号整数排序 LSD Radix Sort (base-256)、3-Way Quicksort、MergeSort 与 HeapSort 在均匀随机与 8 重复键值分布下的操作步数与墙钟耗时。

## 使用与验证

运行 `python3 radix_sort_lab.py --self-test` 校验排序正确性，运行 `python3 radix_sort_lab.py` 复现 12 种子基准并生成 `results.json` 与 `benchmark_plot.png`。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 288 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-19f3。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：3 名独立评审完成复核：H1 均匀 32 位键 LSD Radix 墙钟加速 2.04×（≥2.0× 通过）但操作数占 MergeSort 的 66.67%（>50% 未达预注册阈值，因 4 轮读写 8N 与归并 12N 常数比所致）；H2 少重复键 3-Way QuickSort 比 Radix 快 2.19×（通过）但操作数占比 25.1%（略超 ≤25% 阈值 0.1%）。评审 #2/#3 同时指出 lsd_radix_sort 缺少无符号 32 位整数值域守卫。
- **V3**：保持预注册阈值与 12 种子实测数据零篡改，严格按预注册判据定为「部分成立」（两项墙钟加速均成立，两项操作数比未达阈值）；在 lsd_radix_sort 补齐 [0, 2^32) 输入域 ValueError 守卫并复验自测。

## 权威参照（≥3）

- [D. E. Knuth (1998) — The Art of Computer Programming, Vol. 3: Sorting and Searching (Section 5.2.5)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Bentley & McIlroy (1993) — Engineering a Sort Function (3-Way Partitioning)](https://onlinelibrary.wiley.com/doi/abs/10.1002/spe.4380231105)
- [Cormen et al. (CLRS 4th ed.) — Chapter 8: Sorting in Linear Time](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
