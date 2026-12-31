# Heteromino 4×4 三格骨牌拼图与唯一解验证实验室

- **项目编号**：`heteromino-4x4-tromino-puzzle-lab--gem64k7--p03`
- **所属批次**：`20261231-gem-64k7`（槽位 `P03`）
- **分类**：B · 逻辑谜题、组合推理与约束求解实验室
- **状态**：已完成（V3）
- **入口文件**：`index.html`

## 项目概述

4×4 Heteromino（相邻三格骨牌不得同形同向）交互拼图与 Python 回溯唯一解验证器，内置 HT-1 与 HT-2 两道经穷举验证存在唯一解的题目。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 1,008 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS_WITH_FIXES：实测运行 verify_heteromino.py 确认 HT-1 与 HT-2 均为唯一解，建议补齐使用说明与规则文档。
- **V3**：保持经 verify_heteromino.py 穷举通过的唯一解题库与交互界面，完善 README 与项目元数据。

## 参考资料

- [Nikoli — Heteromino Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/)
- [Knuth, D. E. (2000) — Dancing Links, arXiv:cs/0011047](https://arxiv.org/abs/cs/0011047)
- [Golomb, S. W. (1994) — Polyominoes: Puzzles, Patterns, Problems, and Packings, Princeton University Press](https://press.princeton.edu/books/paperback/9780691024448/polyominoes)
