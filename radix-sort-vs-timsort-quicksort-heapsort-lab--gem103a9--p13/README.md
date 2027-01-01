# 纯 Python 256 基数排序（LSD Radix）vs 三路快排 vs 堆排序 vs C Timsort 12 种子对照实验

- **项目编号**：`radix-sort-vs-timsort-quicksort-heapsort-lab--gem103a9--p13`
- **所属批次**：`20270102-gem-103a9`（槽位 `P13`）
- **分类**：D（探索研发与对照实验）
- **入口文件**：`experiment.py`
- **迭代阶段**：V3（已完成）
- **独立评审数**：3
- **官方实验结论**：`有条件成立`

## 项目简介

12 种子（N=4000，均匀 32 位整数 / 近有序 2% 交换 / 少唯一值 8 键值三种分布）排序基准探索实验：在均匀 32 位整数下纯 Python LSD 基数排序（1.16 ms）显著快于纯 Python 三路快排（3.50 ms，t=−24.44）与堆排序（5.25 ms，t=−6.31），但显著慢于 C 实现 Timsort（0.49 ms，t=+9.38）；在少唯一值分布下显著慢于三路快排（0.86 vs 0.58 ms，t=+7.18，df=11，t_crit=2.201）。官方结论：有条件成立。

## V3 评审修复与复验

依据独立评审（Reviewer-A，MINOR；Reviewer-B/C PASS）为 lsd_radix_sort 增加无符号 32 位整数域守卫（越界抛出 ValueError）并在计时前加入热身轮次消除冷启动偏差，重跑全部 12 种子实验并视觉复审 benchmark_plot.png，结论维持“有条件成立”。

## 权威参照（≥3）

- [Knuth, D. E. (1998): The Art of Computer Programming, Vol. 3: Sorting and Searching (Sec. 5.2.5 Sorting by Distribution)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Bentley, J. L. & McIlroy, M. D. (1993): Engineering a Sort Function (Software: Practice and Experience)](https://doi.org/10.1002/spe.4380231105)
- [CPython listsort.txt — Timsort Design & Adaptive Runs](https://github.com/python/cpython/blob/main/Objects/listsort.txt)
