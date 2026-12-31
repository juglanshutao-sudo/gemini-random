# 分段埃氏筛 vs 经典全量筛/Miller-Rabin/Wheel-6 区间素数 12 种子探索实验

- **项目编号**：`segmented-sieve-vs-classic-wheel-prime-lab--gem62h5--p15`（批次 `20261231-gem-62h5` · 槽位 `P15`）
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **探索研发**：是 ｜ **真实需求证据**：否 ｜ **独立评审数**：3
- **官方结论**：`成立`

## 项目摘要

在 12 个随机高起点大区间（宽度 10^5）上评估分段埃氏筛（SegmentedSieve）与 ClassicFullSieve、DeterministicMR、Wheel6TrialDiv 的素数枚举耗时与工作内存。SegmentedSieve 均耗时 3.77ms、工作内存 149.3 KB，较 ClassicFullSieve（52.11ms, 8,243.1 KB）内存降幅 98.19%、加速 13.8×（t=8.0848, p<0.05），较 DeterministicMR（51.99ms, 0.5 KB 理论 O(1) 标称值）快 13.8×（t=141.4522），较 Wheel6TrialDiv（316.66ms, 0.5 KB 标称值）快 84.0×（t=33.1056）。官方结论：成立。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 976 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）审核：评审员 A 评 PASS，评审员 B/C 均评 PASS_WITH_MINOR（评审员 C 逐比特复现 12 种子耗时、内存与配对 t 统计量，图表无重叠，建议明确标注 DeterministicMR 与 Wheel6TrialDiv 的 0.5 KB 为 O(1) 辅助空间的标称值而非 tracemalloc 峰值）。
- **V3**：在摘要、README 与批次验收报告中显式标注 0.5 KB 为 O(1) 理论标称内存，保留“成立”官方结论并完成合规校验。

## 权威参照

- [Bays, C. & Hudson, R. H. (1977) — The segmented sieve of Eratosthenes and primes in arithmetic progressions to 10^12, BIT Numerical Mathematics 17:121–127](https://link.springer.com/article/10.1007/BF01932283)
- [Crandall, R. & Pomerance, C. (2005) — Prime Numbers: A Computational Perspective (2nd ed.), Springer](https://link.springer.com/book/10.1007/0-387-28979-8)
- [Sorenson, J. P. (1998) — Trading Time for Space in Prime Number Sieves, ANTS-III Lecture Notes in Computer Science 1423](https://link.springer.com/chapter/10.1007/BFb0054861)
