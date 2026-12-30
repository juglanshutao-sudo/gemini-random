# Hex 六边形连通博弈与并查集竞技场 (`hex-board-connection-arena--gem16c1--p03`)

- **批次**：`20261230-gem-16c1` · **槽位**：`P03` · **类别**：`B（经典机制游戏与谜题）`
- **当前阶段**：`V3（已完成）` · **独立评审数**：`1`
- **入口文件**：`index.html`

## 简介

7×7 / 9×9 / 11×11 Hex 棋盘，采用双虚拟边界并查集（DSU）精确判胜、最短虚拟连通距离启发式 AI 与 Pie 换手规则。

## V0—V3 迭代与独立评审记录

- **V2 独立评审发现**：独立评审员 #1 指出 AI 未对一步必胜手（dAI === 0）做短路返回，可能因阻挡加分错失绝杀（MAJOR）。
- **V3 修复与复验**：在 bestAiMove() 中加入 dAI === 0 立即必胜短路与 dHu === 1 紧急阻挡惩罚，复验语法与逻辑通过。

## 权威参照

- [Cameron Browne — Hex Strategy: Making the Right Connections](https://www.routledge.com/Hex-Strategy-Making-the-Right-Connections/Browne/p/book/9781568811178)
- [David Gale — The Game of Hex and the Brouwer Fixed-Point Theorem (AMM, 1979)](https://www.jstor.org/stable/2320146)
- [MoHex — University of Alberta Computer Hex Research Group](https://webdocs.cs.ualberta.ca/~hayward/hex/)
