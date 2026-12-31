# P15 · Baillie-PSW vs 7-Base 确定性 Miller-Rabin / 单基 MR / Fermat 素性检验探索实验

- **项目 ID**：`baillie-psw-vs-miller-rabin-fermat-trial-primality-lab--gem70s4--p15`
- **所属批次**：`20261231-gem-70s4`（阶段 `V3` · 状态 `已完成`）
- **分类**：D · 探索性算法基准、可证伪假设与统计实验
- **入口文件**：`run_experiment.py`
- **探索研发**：是（3 名独立评审）
- **真实需求证据**：否
- **官方结论**：`成立`

## 项目概述

探索研发项目（36 个 Carmichael 数/强伪素数对抗集 + 12 种子 × 1,500 个 48-bit 奇数，df=11）：检验 Baillie-PSW（Base-2 强伪素数 + Selfridge 强 Lucas）能否在零误报前提下快于 64-bit 确定性 7-Base Miller-Rabin。V3 统一四算法小素数预筛后实测：对抗集误报 Baillie-PSW 0/36、MR-Det64 0/36、MR-Base2 2/36 (5.6%)、Fermat-Base2 2/36 (5.6%)；48-bit 批量耗时 Baillie-PSW 3.42 ms 显著快于 MR-Det64 3.91 ms（t=+22.49）。官方结论：成立。

## 实验结果图表

![实验结果对比图](results_chart.png)

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,104 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员核查：评审员 A/B 评 PASS，评审员 C 评 NEEDS_FIX 指出 fermat_b2 缺少与其他三算法相同的 SMALL_PRIMES 试除预筛导致耗时对比不公平，且右图标题略宽。
- **V3**：为 fermat_b2 补齐一致的 SMALL_PRIMES 预筛并精简右图标题；重跑 12 种子实测 Fermat-Base2 降至 1.76 ms（真实快于 MR-Base2 的 1.91 ms），Baillie-PSW 3.42 ms 仍显著快于 MR-Det64 3.91 ms（t=+22.49）且零误报，视觉复验图表通过。

## 权威参考参照

- [Baillie, R. & Wagstaff, S. S. (1980) — Lucas Pseudoprimes, Mathematics of Computation 35(152), 1391–1417](https://doi.org/10.1090/S0025-5718-1980-0583518-6)
- [Pomerance, C., Selfridge, J. L., & Wagstaff, S. S. (1980) — The Pseudoprimes to 25·10⁹, Math. Comp. 35(151)](https://doi.org/10.1090/S0025-5718-1980-0572872-7)
- [Miller, G. L. (1976) / Rabin, M. O. (1980) — Probabilistic Algorithm for Testing Primality, J. Number Theory 12(1)](https://doi.org/10.1016/0022-314X(80)90084-0)
