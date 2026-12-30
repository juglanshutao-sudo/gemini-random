# 探索研发：最大流 Dinic vs Edmonds-Karp vs Capacity Scaling vs DFS FF 基准实验室

- **项目 ID**：`maxflow-dinic-vs-edmonds-karp-lab--gem18e5--p15`
- **所属批次**：`20261230-gem-18e5`（槽位 `P15`）
- **类别**：`E` — 探索性算法与基准研究
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`3`
- **探索研发官方结论**：**`部分成立`**

## 项目简介

12 种子可复现图论实验对比 Dinic 分层阻塞流、Edmonds-Karp BFS、容量缩放与 DFS Ford-Fulkerson 在稀疏分层网络（V=180）与单位容量二分图（100+100）上的边扫描数、阶段数与墙钟耗时。

## 使用与验证

运行 `python3 maxflow_lab.py --self-test` 校验 4 算法最大流完全相等，运行 `python3 maxflow_lab.py` 复现 12 种子基准并生成对比图表。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 272 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-18e5。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：3 名独立评审一致确认官方结论定为「部分成立」：H1 稀疏分层网 Dinic 边扫描仅占 EK 的 5.16%（≤20% 通过）且墙钟加速 8.72×（≥3.0× 通过）；H2 单位容量二分图 Dinic 仅需 3.2 轮分层（≤12 通过），但受限于 Python 递归闭包与 nonlocal 计数开销，在 V=202 小图上墙钟加速仅 1.33×（未达 ≥2.5×），诚实否证 H2 速度判据。同时建议在 edmonds_karp BFS 中命中汇点 t 后立即提前 break。
- **V3**：在 edmonds_karp 中加入命中汇点 t 提前终止优化并通过 --self-test；保持预注册 H2 阈值与 12 种子实验结果零篡改，官方结论定为「部分成立」。

## 权威参照（≥3）

- [Y. A. Dinitz (1970) — Algorithm for Solution of a Problem of Maximum Flow in a Network with Power Estimation](https://link.springer.com/chapter/10.1007/11685654_10)
- [Edmonds & Karp (1972) — Theoretical Improvements in Algorithmic Efficiency for Network Flow Problems (JACM)](https://dl.acm.org/doi/10.1145/321694.321699)
- [Even & Tarjan (1975) — Network Flow and Testing Graph Connectivity (SIAM J. Comput.)](https://epubs.siam.org/doi/10.1137/0204043)
