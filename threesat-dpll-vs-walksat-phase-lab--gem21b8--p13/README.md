# 探索研发：随机 3-SAT 相变区 (α=4.26) 朴素回溯 vs DPLL 单元传播 vs WalkSAT 完备性基准实验室

- **项目 ID**：`threesat-dpll-vs-walksat-phase-lab--gem21b8--p13`
- **所属批次**：`20261230-gem-21b8`（槽位 `P13`）
- **分类**：E — 探索性算法与基准研究
- **定位与评审**：探索研发（3 名独立评审，官方结论：`成立`）
- **入口文件**：`threesat_phase_lab.py`

## 项目简介

12 种子可复现实验在欠约束（α=2.5）、临界相变（α=4.26）与过约束不可满足（α=5.5）三区间（n=32）对比朴素回溯、带单元传播的完备 DPLL 与随机局部搜索 WalkSAT 的求解速度与 UNSAT 证明能力。

## 运行与验证

运行 `python3 threesat_phase_lab.py --self-test` 或 `python3 threesat_phase_lab.py` 复现 12 种子基准与图表。

## V0–V3 迭代记录

- **V0**：完成历史 320 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-21b8。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：3 名独立评审验证全部 SAT 解均满足原 CNF 子句、DPLL 与朴素回溯完备性一致、图表清晰无误：临界区 α=4.26 下 DPLL（0.927 ms）较朴素回溯（146.038 ms，8/12 触发节点上限）加速下界达 157.6×（H1 通过）；α=2.5 下 WalkSAT 命中 12/12，α=5.5 过约束 UNSAT 下 WalkSAT 产生 0 个 UNSAT 证明且耗尽翻转预算 66.367 ms 慢于 DPLL 1.677 ms（H2 通过）。
- **V3**：保持经 3 名独立评审复核的 12 种子实验数据与可视化图表，官方结论确认「成立」。

## 权威参照

- [Davis, Logemann & Loveland (1962) — A Machine Program for Theorem-Proving (CACM)](https://dl.acm.org/doi/10.1145/368273.368557)
- [Selman, Kautz & Cohen (1994) — Noise Strategies for Improving Local Search (AAAI)](https://cdn.aaai.org/AAAI/1994/AAAI94-051.pdf)
- [Mitchell, Selman & Levesque (1992) — Hard and Easy Distributions of SAT Problems (AAAI)](https://cdn.aaai.org/AAAI/1992/AAAI92-071.pdf)
