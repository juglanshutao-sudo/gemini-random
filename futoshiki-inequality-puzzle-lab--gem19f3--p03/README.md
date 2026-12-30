# Futoshiki 不等式拉丁方谜题与精确约束求解实验室

- **项目 ID**：`futoshiki-inequality-puzzle-lab--gem19f3--p03`
- **所属批次**：`20261230-gem-19f3`（槽位 `P03`）
- **类别**：`B` — 逻辑谜题与约束求解
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`

## 项目简介

内置 2 道经独立 Python 穷举验证严格唯一解（SOLUTIONS == 1）的 5×5 Futoshiki 不等式谜题，支持行列冲突与不等号即时高亮及一键回溯求解。

## 使用与验证

在浏览器中打开 `index.html`，左键循环填入 1–5、右键清空，或点击「回溯求解」核验唯一解。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 288 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-19f3。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #1（PASS）：独立 Python 穷举求解器验证 2 道 5×5 关卡均满足相邻约束合法且精确 SOLUTIONS == 1，前端冲突高亮与符号映射无误。
- **V3**：保留经穷举验证的唯一解关卡与前端求解逻辑，完成语法与目录合规复验。

## 权威参照（≥3）

- [Futoshiki Rules & History — The Guardian / Nikoli](https://www.theguardian.com/lifeandstyle/2006/sep/30/games)
- [Haraguchi & Ono (2015) — Approximability of Latin Square Completion-Type Puzzles (Futoshiki)](https://link.springer.com/article/10.1007/s10878-014-9747-y)
- [Simon Tatham's Portable Puzzle Collection — Unequal](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/unequal.html)
