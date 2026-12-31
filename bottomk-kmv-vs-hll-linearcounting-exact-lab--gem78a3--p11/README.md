# 等内存基数估计探索实验：Bottom-k (KMV) vs HyperLogLog / Linear Counting / Exact

- **项目编号**：`bottomk-kmv-vs-hll-linearcounting-exact-lab--gem78a3--p11`
- **所属批次**：`20270101-gem-78a3`（P11）
- **类别**：E · 探索研发与统计基准实验
- **当前阶段**：V3（已完成）
- **独立评审人数**：3
- **官方实验结论**：`已否证`

## 项目简介

12 种子（1001–1012，df=11, t_crit=2.201）等内存预算（256B）流式基数估计对照实验。原假设认为 KMV (k=32) 误差低于 HLL (m=256)，实测 HLL 在 N=5,000（4.235% vs 14.703%, t=+4.974）与 N=50,000（3.682% vs 19.117%, t=+5.825）显著优于 KMV，Linear Counting 在 N=50,000 饱和崩溃（MAPE=68.77%），KMV 胜场 0/3，诚实判定「已否证」。

## V3 评审修复与复验记录

响应三名独立评审意见：(1) `KMVBottomK.estimate()` 增加 `max_val == 0` 除零保护；(2) 修正 `failure_criterion` 中 `t < -2.201` 方向措辞避免歧义；(3) 补充 6-bit 紧凑 HLL 与 CPython `set()` C 层计时方法学说明。复跑 12 种子实验并视觉复查图表，维持诚实「已否证」结论。

## 权威参照

- [Flajolet, P. et al. (2007) HyperLogLog: the analysis of a near-optimal cardinality estimation algorithm — DMTCS](https://algo.inria.fr/flajolet/Publications/FlFuGaMe07.pdf)
- [Beyer, K. et al. (2007) On Synopses for Distinct-Value Estimation Under Multiset Operations — SIGMOD](https://dl.acm.org/doi/10.1145/1247480.1247504)
- [Whang, K.-Y. et al. (1990) A Linear-Time Probabilistic Counting Algorithm for Database Applications — ACM TODS](https://dl.acm.org/doi/10.1145/78922.78925)
