# S3-FIFO (SOSP 2023) vs LRU、LFU-Aging 与 CLOCK 缓存淘汰探索实验

- **项目 ID**：`s3fifo-vs-lru-lfu-clock-cache-eviction-lab--gem52x4--p15`
- **所属批次**：`20261231-gem-52x4`（槽位 `P15`）
- **类别**：D · 探索研发与多基线统计基准实验
- **入口文件**：`experiment.py`
- **独立评审份数**：3（状态：已完成 V3）
- **官方结论**：`有条件成立`

## 项目概述

在容量 C=128 三类访存工况 × 12 种子上对比 S3-FIFO（10% Small / 90% Main / 90% Ghost）、LRU、LFU-Aging 与 CLOCK 的失效率。官方结论：有条件成立（R1 扫描混合 Zipf 失效率 58.72% 显著优于 LRU/CLOCK 64.92% 与 LFU-Aging 60.21% [t<=-24.98]；R3 稳态 Zipf 46.82% 全面领先三基线；但 R2 工作集突变相变下因 Small 准入过滤与 Ghost 延迟失效率升至 21.71%，显著逊于 LRU/CLOCK 的 10.00% [t=+281.00]）。

## V0—V3 迭代与评审修复记录

- **V0**：完成历史 816 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码、单元测试/对照实验与首轮运行验证。
- **V2**：组织 3 名独立只读评审员完成代码、边界条件与统计严谨性审计。
- **V3**：采纳三名独立评审 [MED] 意见：将 S3-FIFO Ghost 队列重构为 OrderedDict 修复命中后残留旧副本缺陷，并将 LFU-Aging 衰减周期调优至 500 步且允许衰减归零（其 R2 失效率由 70.28% 改善至 32.35%），重跑 12 种子并视觉复核图表确认「有条件成立」。

## 权威参照

- [Yang, Zhang, Qiu, Yue & Rashmi (2023) — FIFO Queues are All You Need for Cache Eviction, ACM SOSP 2023](https://doi.org/10.1145/3600006.3613147)
- [Megiddo & Modha (2003) — ARC: A Self-Tuning, Low Overhead Replacement Cache, USENIX FAST](https://www.usenix.org/conference/fast-03/arc-self-tuning-low-overhead-replacement-cache)
- [Corbato (1968) — A Paging Experiment with the Multics System (CLOCK Algorithm)](https://multicians.org/paging-experiment.html)
