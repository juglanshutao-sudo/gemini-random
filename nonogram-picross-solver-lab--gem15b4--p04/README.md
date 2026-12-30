# Nonogram (Picross) Constraint-Propagation Solver Lab

- **项目编号**：`nonogram-picross-solver-lab--gem15b4--p04`（批次 `20261230-gem-15b4` / 槽位 `P04`）
- **分类**：B · 策略博弈与约束求解
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`index.html`

## 简介
Interactive Nonogram / Picross puzzle studio with 3 built-in puzzles (5x5 Heart, 7x7 Anchor, 8x8 Rocket), real-time row/column clue validation, and a genuine constraint-propagation Line-Solver Step button that deduces forced filled/empty cells across all valid line assignments.

## V0–V3 迭代摘要
- **V0**：零重叠查重（对比 224 个历史项目）并在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型并通过初始单元测试/语法检查。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：Added genuine constraint-propagation line solver (validLineAssignments + deduceOneStep) with interactive 'Line-Solver Step (Deduce)' button; verified 0 contradictions across all 3 puzzles (25/25 Heart, 41/49 Anchor, 56/64 Rocket deduced purely by line intersection).

## 权威参考
- [Batenburg, K. J. & Kosters, W. A. (2009) Solving Nonograms by Combining Relaxations — Pattern Recognition](https://doi.org/10.1016/j.patcog.2008.12.003)
- [Ueda, N. & Nagao, T. (1996) NP-Completeness Results for NONOGRAM via Parsimonious Reductions — Tokyo Tech TR](https://en.wikipedia.org/wiki/Nonogram)
- [Wolter, J. (2013) Survey of Paint-by-Number Puzzle Solvers](https://webpbn.com/survey/)
