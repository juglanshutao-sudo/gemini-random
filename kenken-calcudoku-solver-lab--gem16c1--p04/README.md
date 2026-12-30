# KenKen 笼子算术数独约束求解器 (`kenken-calcudoku-solver-lab--gem16c1--p04`)

- **批次**：`20261230-gem-16c1` · **槽位**：`P04` · **类别**：`B（经典机制游戏与谜题）`
- **当前阶段**：`V3（已完成）` · **独立评审数**：`1`
- **入口文件**：`index.html`

## 简介

交互式 4×4 KenKen（Calcudoku）算术谜题与回溯约束传播求解器，实时校验拉丁方行列约束与加减乘除笼子算术。

## V0—V3 迭代与独立评审记录

- **V2 独立评审发现**：独立评审员 #1 穷举枚举发现内置 2 号谜题（4×4 Division & Product）为 0 解死题，且求解器无解时静默失败（CRITICAL）。
- **V3 修复与复验**：替换为经全空间回溯验证严格唯一解（1 solution）的 4×4 乘除法谜题，补全整数整除校验与无解提示，Node.js 实测双题 2/2 求解通过。

## 权威参照

- [KenKen Official Rules & History (Tetsuya Miyamoto)](https://www.kenkenpuzzle.com/howto/solve)
- [Peter Norvig — Solving Every Sudoku Puzzle (Constraint Propagation & Search)](https://norvig.com/sudoku.html)
- [Donald E. Knuth — Dancing Links / Exact Cover (arXiv:cs/0011047)](https://arxiv.org/abs/cs/0011047)
