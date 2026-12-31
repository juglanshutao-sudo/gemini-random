# 分布式一致哈希：Jump Consistent Hash vs Rendezvous、Vnode Ring 与 Modulo 12 种子探索实验

- **项目 ID**：`jump-consistent-vs-rendezvous-ring-mod-hash-lab--gem58d1--p13`
- **所属批次**：`20261231-gem-58d1`（槽位 `P13`）
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成）｜**独立评审人次**：`3`
- **官方实验结论**：`有条件成立`

## 项目简介

在 12 种子（20,000 键、16 初始节点）下对比 JumpHash、Rendezvous（HRW）、150 虚拟节点 Ring 与 Modulo。JumpHash 负载均衡 CV 2.88% 显著优于 VnodeRing 7.983%（t=-18.1968），尾扩 16→17 迁移率仅 5.95%（Modulo 94.045%），且耗时 15.206ms 显著快于 Rendezvous 86.27ms（注：CPython 中 C 加速 `bisect` 使 VnodeRing 为 4.432ms）；但在移除中间节点 #5 时 JumpHash 发生 68.371% 键重映射，远差于 Rendezvous 6.249%。官方结论：有条件成立。

## 实测与验收结果

- 12 种子复跑 PASS：CV JumpHash `2.88%` vs VnodeRing `7.983%` (`t=-18.1968`)；中间节点移除 JumpHash `68.371%` vs Rendezvous `6.249%`；官方结论 `有条件成立`。

## 实验可视化图表

![Benchmark Plot](benchmark_plot.png)

## 迭代记录（V0 → V3）

- **V0**：完成历史 912 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）全部 PASS：完整复现 CV、尾扩迁移、中间节点移除迁移与配对 t 检验；建议在左图补齐误差棒并在 `verdict_reason` 中注明 CPython 下 C 加速 `bisect` 使 VnodeRing 更快的实现细节。
- **V3**：在左图重映射柱状图补齐截断误差棒，并在 `verdict_reason` 中补充 CPython `bisect` 耗时说明，重跑 12 种子并视觉验收更新后的双面板图表。

## 权威参照（≥ 3 项）

- [Lamping, J. & Veach, E. (2014) — A Fast, Minimal Memory, Consistent Hash Algorithm (Jump Consistent Hash), arXiv:1406.2294](https://arxiv.org/abs/1406.2294)
- [Thaler, D. G. & Ravishankar, C. V. (1998) — Using Name-Based Mappings to Increase Hit Rates (Rendezvous / HRW Hashing), IEEE/ACM ToN](https://ieeexplore.ieee.org/document/661087)
- [Karger, D. et al. (1997) — Consistent Hashing and Random Trees, STOC 1997](https://dl.acm.org/doi/10.1145/258533.258660)
