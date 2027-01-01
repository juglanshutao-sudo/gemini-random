# Johnson-Shasha 2Q 缓存 vs LRU / LFU / FIFO 12 种子淘汰策略对照实验

- **项目编号**：`2q-cache-vs-lru-lfu-fifo-eviction-lab--gem97u3--p11`
- **所属批次**：`20270101-gem-97u3`（槽位 `P11`，分类 `D` · 探索性系统算法与鲁棒统计 12 种子对照实验）
- **入口文件**：`experiment.py`
- **探索研发**：是（3 名独立评审）
- **真实需求证据**：否
- **官方科学结论**：`有条件成立`
- **当前状态**：`V3 已完成`

## 核心摘要

12 种子配对 t 检验（cap=64, n=6000, df=11, t_crit=2.201）：R1 热点+顺序扫描下 2Q 命中率 66.93% 显著优于 LRU 63.33%（t=941.79）；R2 相位漂移 Zipf 下 2Q 78.20% 显著优于 LFU 60.46%（t=28.32）；R3 循环遍历（C+8）下 2Q 73.07% 优于 LRU（35.59%）但显著落后于 LFU（83.26%，t=-21.83）。官方结论：有条件成立。

## 基准实验图表

![Benchmark Plot](benchmark_plot.png)

## V0—V3 迭代记录

- **V0**：完成全历史 1,536 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行真实单元测试/基准实验。
- **V2**：完成 3 名独立只读子智能体逐行代码与实验复现评审。
- **V3**：响应 3 名独立评审（A/B/C）：在全部 4 种模拟器中增加空 trace 防护，在 sim_2q 中增加 cap<2 退化保护，并在 results.json 的 checks 字段补齐 R1_2Q_gt_LFU；12 种子复跑 bit-for-bit 复现通过。

## 权威参照（≥ 3 项）

- [T. Johnson & D. Shasha (1994), 2Q: A Low Overhead High Performance Buffer Management Replacement Algorithm (VLDB 1994)](https://www.vldb.org/conf/1994/P439.PDF)
- [N. Megiddo & D. S. Modha (2003), ARC: A Self-Tuning, Low Overhead Replacement Cache (USENIX FAST)](https://www.usenix.org/legacy/events/fast03/tech/full_papers/megiddo/megiddo.pdf)
- [E. J. O'Neil, P. E. O'Neil & G. Weikum (1993), The LRU-K Page Replacement Algorithm for Database Disk Buffering (SIGMOD)](https://doi.org/10.1145/170035.170081)
