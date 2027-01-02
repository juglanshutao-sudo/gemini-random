# BBHash (Limasset 2017) 最小完美哈希 vs CHD / Python Dict / 排序二分对照实验

- **项目 ID**: `bbhash-mphf-vs-chd-dict-binarysearch-lab--gem110h7--p12`
- **批次**: `20270102-gem-110h7`（槽位 `P12`，类别 `D · 探索研发与统计对照实验`）
- **入口文件**: `experiment.py`
- **探索研发项目**: 是
- **真实需求证据**: 否
- **独立评审人数**: 3 名独立只读子智能体
- **官方结论标签**: **【有条件成立】**

## 项目概述

12 独立种子可复现实验（N=2,000 静态 64 位键集合，df=11, t_crit=2.201）：BBHash (γ=2.0) 位空间仅 3.40 bits/key（比排序数组 64.0 bpk 省 94.7%，比 Python dict 295.09 bpk 省 98.8%），构建耗时 5.82 ms 比 CHD（119.53 ms）快 20.5×（t=-35.68），但位密度略高于 CHD（2.57 bpk, t=+51.17）且纯 Python 查询延迟（0.87 µs）高于 C 实现的 dict（0.030 µs）。官方结论：【有条件成立】。

## 探索实验与图表

本实验采用 12 独立随机种子（`101..112`）与配对 $t$ 检验（$df=11, t_{\text{crit}}=2.201$），原始汇总指标见 `results.json`，基准对照图见 `benchmark_plot.png`。

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与独立评审修复记录

- **V0**: 完成全历史 1,744 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**: 完成核心代码、自动化自测/求解器或 12 种子对照实验与图表。
- **V2**: 经 3 名独立只读子智能体代码与统计/视觉审查。
- **V3**: 3 名独立评审确认 12 种子统计检验精度 <1e-9 且图表无重叠，按评审建议在文档中明确说明纯 Python popcount/rank 实现相对原生 C 哈希表的查询常数差异及静态无键存储前提。

## 权威参照（≥3）

- [Limasset, Rizk, Chikhi & Peterlongo (2017): Fast and Scalable Minimal Perfect Hashing for Massive Key Sets (SEA 2017, BBHash)](https://arxiv.org/abs/1702.03154)
- [Belazzougui, Botelho & Dietzfelbinger (2009): Hash, Displace, and Compress (ESA 2009, CHD)](https://cmph.sourceforge.net/papers/esa09.pdf)
- [BBHash Official C++ Implementation (rizkg/BBHash)](https://github.com/rizkg/BBHash)
