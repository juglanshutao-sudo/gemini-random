# 迭代式 Tarjan 双连通分量、割点与桥算法引擎

- **项目编号**: `biconnected-articulation-bridge-engine--gem36e3--p16`（批次 `20261231-gem-36e3` / 槽位 `P16`）
- **分类**: E — 经典数据结构与图算法引擎
- **入口文件**: `biconnected.py`
- **独立评审数**: 1

## 概述

无递归栈溢出风险的迭代 Tarjan 引擎，支持重边区分、非连通图，通过 40 组随机暴力 Oracle 校验与 20000 节点链压力测试。

## V3 修订与复验

V2 独立评审验证空图、单点、重边与 20k 链压力测试均通过，判定 PASS。

## 权威参照

- [Tarjan, R. (1972) — Depth-first search and linear graph algorithms, SICOMP](https://epubs.siam.org/doi/10.1137/0201010)
- [CP-Algorithms — Finding Bridges & Articulation Points](https://cp-algorithms.com/graph/bridge-searching.html)
- [Wikipedia — Biconnected component](https://en.wikipedia.org/wiki/Biconnected_component)
