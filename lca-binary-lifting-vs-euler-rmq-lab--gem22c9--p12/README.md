# 探索研发：树上最近公共祖先 (LCA) 朴素爬树 vs 倍增 Binary Lifting vs 欧拉序 Sparse Table RMQ 基准实验室

- **项目 ID**：`lca-binary-lifting-vs-euler-rmq-lab--gem22c9--p12`
- **所属批次**：`20261230-gem-22c9`（槽位 `P12`）
- **分类**：E — 探索性算法与基准研究
- **定位与评审**：探索研发（3 名独立评审，官方结论：`成立`）
- **入口文件**：`lca_bench_lab.py`

## 项目简介

12 种子可复现实验在平衡随机树、退化长链树与浅星形树（N=1200, Q=1500）上对比朴素爬树、O(log N) 倍增表与 O(1) 欧拉序 Sparse Table RMQ 的预处理成本与查询延迟交叉点。

## 运行与验证

运行 `python3 lca_bench_lab.py --self-test` 或 `python3 lca_bench_lab.py` 复现 12 种子基准与图表。

## V0–V3 迭代记录

- **V0**：完成历史 336 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-22c9。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：3 名独立评审确认 3 种求解器在 n∈{1,2,10,50,120} 全对查询上 100% 一致，并指出 line 166 使用 hash(mode) 受 PYTHONHASHSEED 影响跨进程可复现性（MINOR）。
- **V3**：将 hash(mode) 替换为确定性拓扑偏移（100/200/300）后重跑 12 种子基准并视觉复核 V3 图表：长链查询倍增（0.769 ms）与 RMQ（0.261 ms）较朴素（14.592 ms）分别加速 18.98× 与 55.9×（H1 通过）；三拓扑 RMQ 较倍增查询加速 ≥2.94×（H2 通过）；浅星形树端到端总耗时朴素（0.158 ms）较 RMQ（1.691 ms）快 10.70×（H3 通过），官方结论为「成立」。

## 权威参照

- [Bender & Farach-Colton (2000) — The LCA Problem Revisited (LATIN 2000)](https://link.springer.com/chapter/10.1007/10719839_9)
- [CP-Algorithms — Lowest Common Ancestor (Binary Lifting & Euler Tour RMQ)](https://cp-algorithms.com/graph/lca_binary_lifting.html)
- [Tarjan (1979) — Applications of Path Compression on Balanced Trees (JACM)](https://dl.acm.org/doi/10.1145/322154.322161)
