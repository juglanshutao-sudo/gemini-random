# Waldspurger Stride 步长调度 vs Lottery / Round-Robin / SJF 12 种子公平性对照实验

- **项目编号**：`stride-sched-vs-lottery-rr-sjf-fairness-lab--gem97u3--p13`
- **所属批次**：`20270101-gem-97u3`（槽位 `P13`，分类 `D` · 探索性系统算法与鲁棒统计 12 种子对照实验）
- **入口文件**：`experiment.py`
- **探索研发**：是（3 名独立评审）
- **真实需求证据**：否
- **官方科学结论**：`有条件成立`
- **当前状态**：`V3 已完成`

## 核心摘要

12 种子配对 t 检验（df=11, t_crit=2.201）：R1 静态权重下 Stride L1 比例误差 1.46% 显著优于 Lottery（12.15%）、Round-Robin（60.00%）与 SJF（178.33%）；R2 动态到达下 Stride 误差 1.06% 仍全胜；但在 R3 短交互混合负载中 Stride 平均周转时间 347.1 ticks 显著劣于 SJF（139.0 ticks，t=-44.30）。官方结论：有条件成立。

## 基准实验图表

![Benchmark Plot](benchmark_plot.png)

## V0—V3 迭代记录

- **V0**：完成全历史 1,536 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行真实单元测试/基准实验。
- **V2**：完成 3 名独立只读子智能体逐行代码与实验复现评审。
- **V3**：响应 3 名独立评审（A/B/C）：将 Round-Robin 指针取模改为真实循环 FIFO deque 就绪队列消除动态到达/完成时的跳队偏差，补齐 deterministic 与 sig_worse 字段，重新运行 12 种子实验并视觉复查 benchmark_plot.png 通过。

## 权威参照（≥ 3 项）

- [C. A. Waldspurger & W. E. Weihl (1995), Stride Scheduling: Deterministic Proportional-Share Resource Management (MIT/LCS/TM-528)](https://www.waldspurger.org/carl/papers/stride-mit-tm528.pdf)
- [C. A. Waldspurger & W. E. Weihl (1994), Lottery Scheduling: Flexible Proportional-Share Resource Management (OSDI 1994)](https://www.usenix.org/legacy/publications/library/proceedings/osdi/full_papers/waldspurger.pdf)
- [R. H. Arpaci-Dusseau & A. C. Arpaci-Dusseau (2018), Operating Systems: Three Easy Pieces — Proportional Share](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched-lottery.pdf)
