# Hakoiri 4×4 三符号单连通区域谜题交互与唯一解验证实验室

- **项目编号**：`hakoiri-4x4-tri-symbol-puzzle-lab--gem67p1--p04`（20261231-gem-67p1 / P04）
- **分类**：B · 经典逻辑谜题、约束满足与唯一解验证实验室
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目简介

纯前端 4×4 Hakoiri 三符号（○/△/□）逻辑谜题交互实验室与 Python 穷举验证器 verify_hakoiri.py：每块区域恰含 3 种符号各 1 个、相同符号不得 8 邻域相接且全部已填格四连通，内置 HK-1 与 HK-2 两道严格唯一解（SOLUTIONS=1）关卡。

## 实测验证指标

- `HK-1` 唯一解验证：`SOLUTIONS=1`（`[0,1,0,1,2,3,2,3,0,1,0,1,2,3,2,3]`）
- `HK-2` 唯一解验证：`SOLUTIONS=1`（`[1,2,0,1,3,0,3,2,1,2,1,0,3,0,3,2]`）

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,056 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：运行 verify_hakoiri.py 复核 HK-1 与 HK-2 均严格 SOLUTIONS=1，8 邻域异符与整体 4 连通约束实现无误。
- **V3**：保持核心实现零缺陷并通过终轮回归检查。

## 权威参考资料

- [Puzz.link — Hakoiri (Boxed Symbols) Rules Reference](https://puzz.link/rules.html?hakoiri)
- [Nikoli — Official Japanese Logic Puzzle Catalog](https://www.nikoli.co.jp/en/puzzles/)
- [Russell, S. & Norvig, P. (2020) — Artificial Intelligence: A Modern Approach (CSP & Backtracking)](https://aima.cs.berkeley.edu/)
