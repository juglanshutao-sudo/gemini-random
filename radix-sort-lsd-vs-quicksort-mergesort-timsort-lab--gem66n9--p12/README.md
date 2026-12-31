# LSD 基数排序（Base-256）vs 快速排序 / 归并排序 / C Timsort 12 种子探索实验

- **项目编号**：`P12` (`radix-sort-lsd-vs-quicksort-mergesort-timsort-lab--gem66n9--p12`)
- **所属批次**：`20261231-gem-66n9`
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`run_experiment.py`
- **当前阶段**：`V3`（已完成，独立评审数：3）

## 项目简介

在 12 组随机种子（201..212，N=25,000 无符号 32 位整数）与 100% 精确排序断言下，对比 4 趟 Base-256 LSD 基数排序与纯 Python 迭代快排、自底向上归并及 C 实现 Timsort。实测 LSD 基数排序（11.545 ms）显著快于纯 Python 快排（15.126 ms, t=-20.323）与归并（23.969 ms, t=-203.912），但慢于原生 C Timsort（3.760 ms, t=+101.388）。官方结论：有条件成立。

## 官方实验结论

- **官方结论标签**：`有条件成立`
- **实验产物**：`results.json`、`benchmark_plot.png`（12 种子可复现实验 + 配对 $t$ 检验 `df=11, t_crit=2.201` + 3 名独立评审交叉复核）

## 迭代与独立评审记录

- **V0**：完成历史 1,040 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/验证脚本或 12 种子多基线实验。
- **V2**：3 名独立评审员（A/B/C）交叉评审（B/C 评 PASS，A 评 PASS_WITH_MINOR_FIXES）：确认实验设计与视觉图表无误，建议 quicksort_iterative 先压入大子区间保证 O(log N) 栈深并对 lsd_radix_sort_u32 校验 0<=x<2^32。
- **V3**：已修复 quicksort_iterative 栈压入顺序为 O(log N) 空间并增加 u32 输入范围断言，重跑 12 种子复验 100% 通过，结论保持「有条件成立」。

## 权威参照（≥3）

- [Knuth, D. E. (1998) — The Art of Computer Programming, Vol. 3: Sorting and Searching (2nd ed.), Addison-Wesley](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [McIlroy, P. M., Bostic, K., & McIlroy, M. D. (1993) — Engineering Radix Sort, Computing Systems 6(1), 5–27](https://www.usenix.org/legacy/publications/compsystems/1993/win_mcilroy.pdf)
- [Peters, T. (2002) — CPython listsort.txt (Timsort Design Description)](https://github.com/python/cpython/blob/main/Objects/listsort.txt)
