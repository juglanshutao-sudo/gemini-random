# Cojun 4×4 区域填数与垂直大小约束谜题唯一解实验室

- **项目编号**：`cojun-4x4-region-number-puzzle-lab--gem60f3--p04`（20261231-gem-60f3 · P04）
- **所属类别**：B · 逻辑格点谜题与唯一解验证实验室
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否
- **当前状态**：已完成（V3）

## 项目简介

实现经典 Nikoli Cojun（邻格不等、区域 1..N 完备、同区域上方格必大于下方格）4×4 交互式解题工作室，并附带 `verify_cojun.py` 精确求解器，验证内置关卡 CJ-1 与 CJ-2 均严格唯一解（SOLUTIONS=1）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 944 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、自测/基准脚本与首轮验证。
- **V2（独立评审）**：独立评审员 A 评定 PASS：`verify_cojun.py` 验证 CJ-1 与 CJ-2 均严格唯一解，前端交互填数与三项核心约束实时冲突高亮准确。
- **V3（修复复验）**：复跑 `verify_cojun.py` 确认 CJ-1 与 CJ-2 严格唯一解，完成 V3 验收归档。

## 复验结果

运行 `python3 verify_cojun.py` 实测 CJ-1 与 CJ-2 均输出 `SOLUTIONS=1`。

## 权威参照（≥3）

- [Nikoli — Cojun Puzzle Official Rules](https://www.nikoli.co.jp/en/puzzles/)
- [Puzzle Baron / Logic Masters Deutschland — Cojun Rules & Constraints](https://logic-masters.de/Raetselportal/)
- [Rossi, F. et al. (2006) — Handbook of Constraint Programming, Elsevier](https://www.sciencedirect.com/book/9780444527264/handbook-of-constraint-programming)
