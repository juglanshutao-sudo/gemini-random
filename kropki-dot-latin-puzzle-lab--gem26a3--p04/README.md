# Kropki 黑白点拉丁方逻辑益智与唯一解验证实验室

- **项目 ID**：`kropki-dot-latin-puzzle-lab--gem26a3--p04`
- **所属批次**：`20261230-gem-26a3`（槽位 `P04`）
- **类别**：`B` — 经典逻辑益智与唯一解验证实验室
- **状态**：`已完成 (V3)`
- **独立评审人数**：`1`
- **主入口**：`index.html`

## 简介

交互式 Kropki 逻辑益智（白点差为 1、黑点为 2 倍、无点否定约束 + 拉丁方行列无重复），配套 verify_kropki.py 完备约束求解器，验证 2 套内置 4×4 谜题严格满足 SOLUTIONS=1 唯一解。

## V2 独立评审与 V3 修复复验

独立评审 #1 实测 verify_kropki.py 验证两套内置谜题均为 SOLUTIONS=1 且与前端约束一致（PASS w/ minor：行列冲突高亮单元格，点约束冲突计数实时显示）。

## 权威参考资料

- [Kropki — World Puzzle Federation Rules](https://www.worldpuzzle.org/)
- [Kropki Sudoku & Latin Square Rules — Cracking The Cryptic](https://crackingthecryptic.com/)
- [Latin square — Wolfram MathWorld](https://mathworld.wolfram.com/LatinSquare.html)
