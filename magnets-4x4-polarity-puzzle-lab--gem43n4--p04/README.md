# Magnets（磁铁极性）4×4 多米诺约束谜题实验室

- **项目编号**：`magnets-4x4-polarity-puzzle-lab--gem43n4--p04`（Batch `20261231-gem-43n4` / `P04`）
- **分类**：B — 经典逻辑谜题可验证实验室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

交互式 4×4 Magnets 磁极逻辑谜题，支持多米诺边界高亮、行列正负极计数校验与同极相邻冲突检测，附 Python 回溯唯一解验证脚本（MG-1/MG-2 均验证 SOLUTIONS=1）。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 672 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #1 建议为多米诺骨牌外边界增加粗实线、内部隔断使用虚线区分，并通过 Node vm 语法与唯一解复验。

## 权威参考（≥3）

- [Simon Tatham's Portable Puzzle Collection: Magnets](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/magnets.html)
- [Puzzle Baron: Logic Grid & Polarity Puzzles](https://www.logic-puzzles.org/)
- [CSP Backtracking for Domino Placement](https://en.wikipedia.org/wiki/Constraint_satisfaction_problem)
