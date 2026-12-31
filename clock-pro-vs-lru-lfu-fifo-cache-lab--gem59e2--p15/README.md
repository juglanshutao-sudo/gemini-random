# 自适应缓存淘汰：CLOCK-Pro vs LRU、LFU 与 FIFO 12 种子探索实验

- **项目 ID**：`clock-pro-vs-lru-lfu-fifo-cache-lab--gem59e2--p15`
- **所属批次**：`20261231-gem-59e2`（P15）
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **阶段状态**：`V3`（已完成）

## 简介与实测结果

在 12 种子（容量 C=64、6,000 次访问）3 类负载上对比标准 CLOCK-Pro（热页/驻留冷页/非驻留测试幽灵页与自适应 m_cold）与 LRU、LFU、FIFO 的缓存命中率。实测 CLOCK-Pro 在阶段漂移负载（recency_phase_shift）严格胜出（84.651% 对比 LRU 83.907%、t=+15.5391，且远超 LFU 28.774%）；稳态 Zipf 下达 71.722%（+5.74% 超越 LRU，与 LFU 72.079% 无显著差异 t=-1.8637）；顺序扫描污染下达 78.631%（+5.56% 抗扫描超越 LRU，略低于 LFU 78.768%）。官方结论：有条件成立。

## 探索研发结论

- **官方结论标签**：`有条件成立`
- **独立评审人数**：3 名（A/B/C 全部独立复现与图表验收）
- **基准对比图表**：见同目录 `benchmark_plot.png` 与 `results.json`

## 迭代记录（V0–V3）

- **V0**：完成历史 928 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）深度把关：评审员 A 敏锐指出 V1 虽以 `clock-pro` 命名却仅实现了基础 CLOCK（Second-Chance），判为 FAIL 要求实现真正的 CLOCK-Pro 三指针自适应算法；评审员 B/C 同时提出空序列与 `cap <= 0` 保护及统一 0–108% 纵轴。
- **V3**：完整重写 `sim_clock_pro()` 实现 Jiang-Chen-Zhang (USENIX ATC 2005) 标准三指针热/冷/测试幽灵页与自适应 `m_cold` 机制，为全部 4 个模拟器补齐空序列与 `cap <= 0` 防护并统一图表 0–108% 纵轴；重跑 12 种子实验并视觉验收新图，CLOCK-Pro 在阶段漂移严格胜出且抗扫描+5.56%超越 LRU，官方结论客观更新为“有条件成立”。

## 权威参照（≥ 3 项）

- [Jiang, S., Chen, F. & Zhang, X. (2005) — CLOCK-Pro: An Effective Improvement of the CLOCK Replacement, USENIX ATC 2005](https://www.usenix.org/legacy/event/usenix05/tech/general/full_papers/jiang/jiang.pdf)
- [Megiddo, N. & Modha, D. S. (2003) — ARC: A Self-Tuning, Low Overhead Replacement Cache, USENIX FAST 2003](https://www.usenix.org/legacy/events/fast03/tech/full_papers/megiddo/megiddo.pdf)
- [Corbato, F. J. (1968) — A Paging Experiment with the Multics System, MIT Project MAC](https://multicians.org/paging-experiment.pdf)
