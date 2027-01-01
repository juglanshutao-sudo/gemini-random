# Rendezvous (HRW) vs Modulo / Consistent Hash Ring / Jump Hash 12 种子重分布探索实验

- **项目编号**：`rendezvous-hrw-vs-modulo-ring-jump-hash-lab--gem100x6--p13`
- **所属批次**：`20270102-gem-100x6`（槽位 `P13`，类别 `D · 探索研发与对照实验`）
- **入口文件**：`experiment.py`
- **独立评审人数**：3 名（已完成 V0—V3 迭代闭环）
- **官方实验结论**：`成立`

## 项目简介

12 种子（N_KEYS=10,000, N=16 节点单节点故障）对照实验：HRW 键迁移率 6.23% ± 0.25% 紧贴理论下界 1/16=6.25%，远优于 JumpHash 紧缩重编号（68.39%）与 Modulo（93.80%）；同时 HRW 负载均衡变异系数 CV 4.35% ± 0.65% 显著优于 16 虚节点哈希环 14.90% ± 1.03%（t=-34.12, df=11）。官方结论：成立。

## V0—V3 迭代记录

- **V0**：完成全历史 1,584 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行自动化测试/12 种子基准实验。
- **V2**：组织 3 名独立只读子智能体完成代码、安全与实验统计评审。
- **V3**：综合 3 名独立评审（Reviewer-A/B/C）修正 docstring 键数标注（20,000→10,000）并移除未使用随机句柄 rng，重跑 12 种子统计复验完全一致。

## 权威参照

- [Thaler, D. & Ravishankar, C. (1998): Using Name-Based Mappings to Increase Hit Rates (IEEE/ACM ToN)](https://doi.org/10.1109/90.663936)
- [Karger, D. et al. (1997): Consistent Hashing and Random Trees (STOC)](https://doi.org/10.1145/258533.258660)
- [Lamping, J. & Veach, E. (2014): A Fast, Minimal Memory, Consistent Hash Algorithm (Jump Consistent Hash)](https://arxiv.org/abs/1406.2294)
