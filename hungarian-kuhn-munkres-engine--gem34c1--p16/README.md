# P16 — 匈牙利算法（Kuhn–Munkres O(n³) 势能归约）最优指派与差分验证引擎

- **项目 ID**：`hungarian-kuhn-munkres-engine--gem34c1--p16`
- **所属批次**：`20261231-gem-34c1`
- **类别**：`E`（数据结构、算法引擎与差分验证）
- **入口文件**：`hungarian_engine.py`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

纯 Python 实现 O(n²m) 最短增广路 Kuhn–Munkres 最优线性指派引擎，原生支持矩形代价矩阵、最小/最大权指派、尺度自适应对偶可行性与互补松弛性在线校验，通过 800 次暴力全排列预言机差分测试、1e12 大数值稳定性校验与 120×120 压力测试。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`hungarian_engine.py`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #2 核验算法与对偶检验完全正确，建议对偶容差按矩阵量级缩放（防 1e12 量级浮点误报）并校验锯齿矩阵与非有限值输入（MINOR）。
- **V3**：V3 实现尺度自适应容差 eps = 1e-9 * max(1.0, max_abs) 与非矩形/NaN/Inf 输入校验，复验 --self-test 800 次差分 + 1e12 + 120×120 压测全部通过。

## 权威参照

- [Kuhn, H. W. (1955) — The Hungarian Method for the Assignment Problem, Naval Research Logistics Quarterly](https://doi.org/10.1002/nav.3800020109)
- [Munkres, J. (1957) — Algorithms for the Assignment and Transportation Problems, J. SIAM](https://doi.org/10.1137/0105003)
- [Jonker, R. & Volgenant, A. (1987) — A Shortest Augmenting Path Algorithm for Dense and Sparse Linear Assignment Problems, Computing](https://doi.org/10.1007/BF02278710)
