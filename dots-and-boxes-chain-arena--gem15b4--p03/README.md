# Dots and Boxes Chain & Double-Cross Strategy Arena

- **项目编号**：`dots-and-boxes-chain-arena--gem15b4--p03`（批次 `20261230-gem-15b4` / 槽位 `P03`）
- **分类**：B · 策略博弈与约束求解
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`index.html`

## 简介
Interactive Dots and Boxes strategy arena on configurable grids with live box-valence analysis, safe-move filtering, greedy chain capture, and endgame Double-Cross (double-dealing) sacrifice AI.

## V0–V3 迭代摘要
- **V0**：零重叠查重（对比 224 个历史项目）并在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型并通过初始单元测试/语法检查。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：Stored and cleared pending aiTimer in initGame() to eliminate stale AI moves after reset, and implemented endgame Double-Cross sacrifice logic in aiTurn() when holding control of a long chain.

## 权威参考
- [Berlekamp, E. R. (2000) The Dots-and-Boxes Game: Sophisticated Child's Play — A K Peters](https://en.wikipedia.org/wiki/Dots_and_boxes)
- [Berlekamp, E. R., Conway, J. H. & Guy, R. K. (2001) Winning Ways for Your Mathematical Plays, Vol. 3](https://doi.org/10.1201/9781003071976)
- [Wilson, D. (2002) Dots-and-Boxes Analysis & Double-Cross Strategy](https://wilson.engr.wisc.edu/boxes/)
