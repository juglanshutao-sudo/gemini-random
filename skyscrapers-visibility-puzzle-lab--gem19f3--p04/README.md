# Skyscrapers 摩天大楼视线谜题与精确回溯求解实验室

- **项目 ID**：`skyscrapers-visibility-puzzle-lab--gem19f3--p04`
- **所属批次**：`20261230-gem-19f3`（槽位 `P04`）
- **类别**：`B` — 逻辑谜题与约束求解
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`

## 项目简介

内置 2 道经独立 Python 穷举验证严格唯一解（SOLUTIONS == 1）的 5×5 摩天大楼视线谜题，支持四侧视线计数实时核验、拉丁方冲突提示与回溯求解。

## 使用与验证

在浏览器中打开 `index.html`，点击格子填入 1–5 层高直至满足四周视线线索，或点击「回溯求解」。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 288 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-19f3。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #1（PASS）：独立 Python 穷举求解器验证 2 道 5×5 关卡均满足精确 SOLUTIONS == 1，四侧视线计数与回溯剪枝逻辑正确。
- **V3**：保留经穷举验证的唯一解关卡与前端实现，完成语法与目录合规复验。

## 权威参照（≥3）

- [Skyscrapers Puzzle Rules — BrainBashers / Nikoli Variants](https://www.brainbashers.com/skyscrapershelp.asp)
- [Simon Tatham's Portable Puzzle Collection — Towers](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/towers.html)
- [Constraint Satisfaction & Latin Square Puzzles — Russell & Norvig AIMA](https://aima.cs.berkeley.edu/)
