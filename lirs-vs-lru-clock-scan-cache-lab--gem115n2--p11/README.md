# LIRS 抗扫描缓存淘汰 vs LRU / CLOCK / FIFO 多负载 12 种子对照实验

- **项目编号**：`lirs-vs-lru-clock-scan-cache-lab--gem115n2--p11`
- **所属批次**：`20270102-gem-115n2`（Slot `P11`）
- **类别**：D. 探索研发与对照基准实验室
- **阶段与状态**：`V3` · `已完成`
- **入口文件**：`experiment.py`
- **独立评审数**：3 名独立只读子智能体
- **官方实验结论**：`有条件成立`

## 项目摘要

12 种子（C=64, n=4000, df=11, t_crit=2.201）实测：在扫描混合负载下 LIRS 命中率 72.385% 显著领先 LRU/CLOCK/FIFO（59.321%，+13.065 pp，t=858.448）；但在阶段切换近因负载下 LIRS（81.279%）显著低于 LRU（88.679%，t=-174.917）。官方结论：有条件成立。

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
- **V3**：综合 3 名独立评审（A/B/C）意见：在 HIR_RES 命中晋升分支加入 len(Q)>=lirs_hir 防御性淘汰检查以确保严格容量不变量，修正注释行位，并在 benchmark_plot.png 中补充 ±1 SD 与 n=4000 标注及无碰撞标签偏移；重跑与视觉复验全部通过，官方结论维持「有条件成立」。

## 权威参照（≥3）

- [Jiang, S. & Zhang, X. (2002) — LIRS: An Efficient Low Inter-reference Recency Set Replacement Policy to Improve Buffer Cache Performance, ACM SIGMETRICS 2002](https://doi.org/10.1145/511334.511340)
- [Megiddo, N. & Modha, D. S. (2003) — ARC: A Self-Tuning, Low Overhead Replacement Cache, USENIX FAST 2003](https://www.usenix.org/conference/fast-03/arc-self-tuning-low-overhead-replacement-cache)
- [Corbato, F. J. (1968) — A Paging Experiment with the Multics System (CLOCK algorithm)](https://multicians.org/paging-experiment.html)
