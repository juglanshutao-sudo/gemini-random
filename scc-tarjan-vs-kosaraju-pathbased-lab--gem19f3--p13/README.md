# 探索研发：有向图强连通分量 (SCC) Tarjan vs Kosaraju vs Gabow 遍历与耗时基准实验室

- **项目 ID**：`scc-tarjan-vs-kosaraju-pathbased-lab--gem19f3--p13`
- **所属批次**：`20261230-gem-19f3`（槽位 `P13`）
- **类别**：`E` — 探索性算法与基准研究
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`3`
- **探索研发官方结论**：**`部分成立`**

## 项目简介

12 种子可复现图论实验对比全迭代版 Tarjan、Gabow 路径栈算法与两遍 Kosaraju 在稀疏随机有向图（V=3000, E=9000）及 30 簇链式 SCC 图上的边扫描量、墙钟耗时与划分一致性。

## 使用与验证

运行 `python3 scc_bench_lab.py --self-test` 校验 SCC 划分一致性，运行 `python3 scc_bench_lab.py` 复现 12 种子基准。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 288 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-19f3。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：3 名独立评审完成复核：3 种迭代实现在全部基准与空图/自环/重边/孤立点边界上 100% 一致；H1 稀疏随机图单遍 Tarjan/Gabow 边扫描占 Kosaraju（含转置建图 3E）的 33.33%（≤55% 通过），但因 Python 元组栈帧开销墙钟加速仅 1.25×/1.26×（<1.5× 未达标）；H2 30 簇链式 SCC 图 100% 一致且 Tarjan 加速 2.39×（≥1.5× 通过）。
- **V3**：保持预注册阈值与 12 种子实测数据零篡改，诚实记录 H1 稀疏随机图 Python 栈常数因子导致墙钟未达 1.5×，官方结论定为「部分成立」。

## 权威参照（≥3）

- [R. E. Tarjan (1972) — Depth-First Search and Linear Graph Algorithms (SIAM J. Comput.)](https://epubs.siam.org/doi/10.1137/0201010)
- [H. N. Gabow (2000) — Path-Based Depth-First Search for Strong and Biconnected Components (IPL)](https://www.sciencedirect.com/science/article/abs/pii/S002001900000051X)
- [Sharir (1981) — A Strong-Connectivity Algorithm and Its Applications in Data Flow Analysis (Kosaraju-Sharir)](https://www.sciencedirect.com/science/article/pii/0898122181900080)
