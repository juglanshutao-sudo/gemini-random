# Google Maglev 一致性哈希 vs 64-Vnode 哈希环 / Rendezvous / Modulo 12 种子探索实验

- **项目编号**：`maglev-consistent-hash-vs-ring-rendezvous-mod-lab--gem64k7--p12`
- **所属批次**：`20261231-gem-64k7`（槽位 `P12`）
- **分类**：D · 探索研发与多基线算法实证实验室
- **状态**：已完成（V3）
- **入口文件**：`experiment.py`

## 项目概述

在 N=32 后端、20,000 键、Maglev 表长 M=65537 与 12 种子下，对比 Maglev 与 HashRing64 / Rendezvous(HRW) / Modulo 的负载变异系数 (CV)、单节点掉线扰动率与查表耗时。实测 Maglev 负载 CV=3.91% 显著优于 HashRing64=12.82%（t=-16.58）；查表耗时 1.10ms 显著快于 HashRing64 (4.30ms) 与 Rendezvous (148.58ms)；但单节点掉线扰动 5.04% 显著高于 Rendezvous (3.15%, t=33.56) 与 HashRing64 (3.24%, t=13.68)。官方结论：有条件成立。

## 官方实验结论

- **结论标签**：`有条件成立`
- **独立评审人数**：3 名（A/B/C 全覆盖）

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 1,008 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）全覆盖审核：均评 PASS_WITH_FIXES，共同指出 Maglev 扰动率（5.04%）显著高于 Rendezvous（3.15%）与 HashRing64（3.24%），原“成立”标签过于乐观，应据实降级为“有条件成立”，补充 Maglev vs HashRing64 扰动 t 检验并加入预热与多次中位计时。
- **V3**：已新增 disruption_Maglev_vs_HashRing64 配对 t 检验（t=13.68）、查表预热与 3 次中位耗时采样，并将官方结论诚实修正为“有条件成立”，重绘并视觉复检 benchmark_plot.png 通过。

## 参考资料

- [Eisenbud, D. E. et al. (2016) — Maglev: A Fast and Reliable Software Network Load Balancer, USENIX NSDI 2016](https://www.usenix.org/conference/nsdi16/technical-sessions/presentation/eisenbud)
- [Karger, D. et al. (1997) — Consistent Hashing and Random Trees, ACM STOC 1997](https://doi.org/10.1145/258533.258660)
- [Thaler, D. G. & Ravishankar, C. V. (1998) — Using Name-Based Mappings to Increase Hit Rates (Rendezvous/HRW), IEEE/ACM ToN](https://doi.org/10.1109/90.663936)
