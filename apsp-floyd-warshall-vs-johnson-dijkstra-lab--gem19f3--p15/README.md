# 探索研发：全源最短路 (APSP) Floyd-Warshall vs Johnson vs N×Dijkstra 稀疏/稠密图基准实验室

- **项目 ID**：`apsp-floyd-warshall-vs-johnson-dijkstra-lab--gem19f3--p15`
- **所属批次**：`20261230-gem-19f3`（槽位 `P15`）
- **类别**：`E` — 探索性算法与基准研究
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`3`
- **探索研发官方结论**：**`成立`**

## 项目简介

12 种子可复现图论实验对比 Floyd-Warshall、Johnson（Bellman-Ford 重赋权 + 负环检测 + N×Dijkstra）与重复 Dijkstra 在稀疏（V=120, E=360）及稠密（V=120, E=8500）有向图上的性能交叉点。

## 使用与验证

运行 `python3 apsp_bench_lab.py --self-test` 校验全源最短路、不连通负边与负环拦截，运行 `python3 apsp_bench_lab.py` 复现 12 种子基准。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 288 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-19f3。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：3 名独立评审指出 2 个真实缺陷：评审 #2/#3 发现 apsp_johnson 缺少 Bellman-Ford 负权环检测（遇负环会在 Dijkstra 死循环）且 apsp_floyd_warshall 漏检 dk[j]==INF 导致不连通负权边污染 INF；同时确认正权稀疏/稠密交叉核心发现成立。
- **V3**：在 apsp_johnson 补齐第 n 轮负权环检测并抛出 ValueError、在 apsp_floyd_warshall 补齐 dk[j]==INF 守卫、扩充负环与不连通负边回归自测并重跑 12 种子基准：H1 稀疏图 Johnson 操作数 2.52%（≤15%）、加速 5.80×（≥3.0×）通过；H2 稠密图 Johnson 加速 0.99×（<1.5×，Floyd-Warshall 更快）通过，图表视觉核验无裁切，官方结论定为「成立」。

## 权威参照（≥3）

- [D. B. Johnson (1977) — Efficient Algorithms for Shortest Paths in Sparse Networks (JACM)](https://dl.acm.org/doi/10.1145/321992.321993)
- [R. W. Floyd (1962) — Algorithm 97: Shortest Path (CACM)](https://dl.acm.org/doi/10.1145/367766.368168)
- [Cormen et al. (CLRS 4th ed.) — Chapter 23: All-Pairs Shortest Paths](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
