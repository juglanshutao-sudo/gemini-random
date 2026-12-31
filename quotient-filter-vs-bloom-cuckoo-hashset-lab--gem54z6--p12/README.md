# Quotient Filter 商过滤器 vs Bloom、Cuckoo 与 HashSet 探索实验

- **项目编号**：`quotient-filter-vs-bloom-cuckoo-hashset-lab--gem54z6--p12`
- **所属批次**：`20261231-gem-54z6`（槽位 `P12`）
- **分类**：D · 探索研发与多基线统计基准实验
- **当前阶段**：`V3`（已完成）
- **独立评审份数**：`3`
- **入口文件**：`experiment.py`

## 项目简介

在等空间 2,816 B（m=2048 槽）下跨 α=0.70、α=0.90 高负载与 50% 删除-重插扰动 3 工况 × 12 种子对比 Quotient Filter (r=8)、Bloom Filter、等空间 Cuckoo Filter (b=4, r=11) 与 Python HashSet (217.6 KB)。官方结论：有条件成立（QF 全程 0 假阴性，删除后已删键 FPR 仅 0.27% 远优于不可删除的 Bloom 100% [t=-1224.14]；但高负载 α=0.90 下线性探测簇合并导致平均探针步数由 5.23 暴增 11.1× 至 57.83 [t=+8.622, sig=True]，且静态 α=0.70 FPR 0.25% 略高于 Bloom 0.15%）。

## 官方探索结论

- **结论标签**：`有条件成立`
- **多基线与图表**：见同目录 `results.json` 与 `benchmark_plot.png`。

## 验证与复测结果

- 12 种子 df=11：QF probes 0.70=5.225 -> 0.90=57.829 (t=+8.6216, sig=True)；等空间 2816B FPR@0.70: QF=0.25%, Bloom=0.15%, Cuckoo=0.30%；HashSet=217,591B；全工况 max_fnr=0.0。

## 迭代与评审修复记录

- **V0**：完成历史 848 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能/算法实现、自测与基准实验。
- **V2**：组织 3 名独立只读评审员进行源码、边界与统计审计。
- **V3**：采纳独立评审员 A/B/C 意见：将 Cuckoo Filter 指纹宽度由 8 位调整为 11 位以严格对齐 2,816 字节等空间预算（α=0.70 FPR 由 2.11% 修正为公平的 0.30%），在 Panel 2 补全 ±1 std 误差线并将 Panel 1/2 标签全部锚定于误差帽之上，复跑 12 种子并视觉复验零遮挡。

## 权威参照

- [Bender, M. A. et al. (2012) — Don't Thrash: How to Cache Your Hash on Flash (Quotient Filter), PVLDB 5(11)](https://doi.org/10.14778/2350229.2350275)
- [Fan, B. et al. (2014) — Cuckoo Filter: Practically Better Than Bloom, ACM CoNEXT](https://doi.org/10.1145/2674005.2674994)
- [Bloom, B. H. (1970) — Space/Time Trade-offs in Hash Coding with Allowable Errors, CACM 13(7)](https://doi.org/10.1145/362686.362692)
