# Nondango 4×4 圆圈区域唯一解逻辑谜题实验室

- **项目编号**：`nondango-4x4-circle-region-puzzle-lab--gem62h5--p03`（批次 `20261231-gem-62h5` · 槽位 `P03`）
- **分类**：B · 逻辑谜题与唯一解约束求解实验室
- **入口文件**：`index.html`
- **探索研发**：否 ｜ **真实需求证据**：否 ｜ **独立评审数**：1

## 项目摘要

交互式 4×4 Nondango 逻辑谜题（每区域恰含 1 个黑圆圈，且横/竖/对角线不允许连续三个同色圆圈）及独立精确回溯求解校验器 verify_nondango.py。内置两道穷举验证的唯一解关卡：ND-1 (SOLUTIONS=1, BLACK=[4, 6, 8, 10]) 与 ND-2 (SOLUTIONS=1, BLACK=[0, 6, 9, 15])。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 976 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：独立运行 verify_nondango.py 复核两道关卡的 2^16 穷举唯一解，确认前端约束判定与求解器完全等价。
- **V3**：归档元数据与验证记录，通过全仓合规校验。

## 权威参照

- [Nikoli — Nondango Official Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/nondango/)
- [Puzz.link — Nondango Interactive Rules & Corpus](https://puzz.link/rules.html?nondango)
- [Knuth, D. E. (2020) — The Art of Computer Programming, Vol. 4B: Combinatorial Algorithms (Backtracking)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
