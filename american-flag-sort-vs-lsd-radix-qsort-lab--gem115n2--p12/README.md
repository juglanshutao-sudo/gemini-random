# American Flag Sort 原地基数排序 vs LSD Radix / 3-Way QSort / Mergesort 12 种子对照实验

- **项目编号**：`american-flag-sort-vs-lsd-radix-qsort-lab--gem115n2--p12`
- **所属批次**：`20270102-gem-115n2`（Slot `P12`）
- **类别**：D. 探索研发与对照基准实验室
- **阶段与状态**：`V3` · `已完成`
- **入口文件**：`experiment.py`
- **独立评审数**：3 名独立只读子智能体
- **官方实验结论**：`部分成立`

## 项目摘要

12 种子（N=6000 个 32 位无符号整数，纯耗时与 tracemalloc 解耦独立测量）：American Flag Sort 峰值辅助内存（57.23 KB）显著低于 LSD Radix（58.67 KB，t=-63.548）与 Mergesort（140.86 KB，t=-3423.257），但纯耗时（4.787 ms）显著慢于 LSD Radix（2.474 ms，t=17.049）与 Mergesort（4.292 ms，t=5.934），与 3WayQSort（4.894 ms，t=-0.606）无显著差异。官方结论：部分成立。

## 复现与验证

```bash
python3 experiment.py
```

## 基准对比图表

![Benchmark Plot](benchmark_plot.png)

## 迭代记录（V0—V3）

- **V0**：完成历史 1,824 个项目零重叠查重并在 `lab/coordination` 分支完成第 115 批登记。
- **V1**：完成核心可运行实现、单元测试/自检脚本及探索项目 12 种子对照实验与基准图表生成。
- **V2**：完成 3 名独立只读子智能体评审。
- **V3**：综合 3 名独立评审（A/B/C）意见：将 time.perf_counter() 与 tracemalloc 彻底解耦为两次独立测量以消除监控探针扭曲，修复 paired_t 零方差分支，在 results.json 补齐 time_sd_d/mem_sd_d，并修正 benchmark_plot.png y 轴上限与标签偏移消除误差棒/边框碰撞；重跑与视觉复验全部通过，官方结论「部分成立」。

## 权威参照（≥3）

- [McIlroy, P. M., Bostic, K., & McIlroy, M. D. (1993) — Engineering Radix Sort (American Flag Sort), Computing Systems 6(1): 5–27](https://www.usenix.org/legacy/publications/compsystems/1993/win_mcilroy.pdf)
- [Bentley, J. L. & Sedgewick, R. (1997) — Fast Algorithms for Sorting and Searching Strings (3-Way Quicksort), SODA 1997](https://www.cs.princeton.edu/~rs/strings/)
- [Knuth, D. E. (1998) — The Art of Computer Programming, Vol. 3: Sorting and Searching (2nd ed.)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
