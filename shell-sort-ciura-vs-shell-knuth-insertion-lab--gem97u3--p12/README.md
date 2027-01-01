# Shell Sort Ciura 增量序列 vs Knuth / 原始希尔 / 插入排序 12 种子对照实验

- **项目编号**：`shell-sort-ciura-vs-shell-knuth-insertion-lab--gem97u3--p12`
- **所属批次**：`20270101-gem-97u3`（槽位 `P12`，分类 `D` · 探索性系统算法与鲁棒统计 12 种子对照实验）
- **入口文件**：`experiment.py`
- **探索研发**：是（3 名独立评审）
- **真实需求证据**：否
- **官方科学结论**：`有条件成立`
- **当前状态**：`V3 已完成`

## 核心摘要

12 种子配对 t 检验（N=1024, df=11, t_crit=2.201）：R1 均匀随机下 Ciura 精确比较次数 13449 显著低于 Knuth（14436，t=6.67）与 Shell-Orig（25936）；R2 奇偶对抗排列下 Ciura（11189）碾压 Shell-Orig（140312）但略逊于 Knuth（10545）；R3 近乎有序下插入排序（1048）显著优于 Ciura（6988）。官方结论：有条件成立。

## 基准实验图表

![Benchmark Plot](benchmark_plot.png)

## V0—V3 迭代记录

- **V0**：完成全历史 1,536 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行真实单元测试/基准实验。
- **V2**：完成 3 名独立只读子智能体逐行代码与实验复现评审。
- **V3**：响应 3 名独立评审（A/B/C）：在 ttests 中新增 deterministic 标志显式区分零方差确定性差异与随机 t 统计量，并在 checks 中补齐 R2_Ciura_lt_Knuth 与 R3_Ciura_lt_Knuth；12 种子复跑与排序正确性断言全通过。

## 权威参照（≥ 3 项）

- [Marcin Ciura (2001), Best Increments for the Average Case of Shellsort (FCT 2001, LNCS 2138)](https://doi.org/10.1007/3-540-44669-9_12)
- [Donald E. Knuth (1998), The Art of Computer Programming, Vol. 3: Sorting and Searching (2nd ed.)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [D. L. Shell (1959), A High-Speed Sorting Procedure (Communications of the ACM 2(7):30–32)](https://doi.org/10.1145/368370.368387)
