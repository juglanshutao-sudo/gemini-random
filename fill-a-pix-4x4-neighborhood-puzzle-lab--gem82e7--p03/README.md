# Fill-a-Pix 4×4 3×3 邻域像素逻辑谜题实验室

- **项目编号**：`fill-a-pix-4x4-neighborhood-puzzle-lab--gem82e7--p03`
- **所属批次**：`20270101-gem-82e7`（槽位 `P03`，类别 `B`）
- **入口文件**：`index.html / verify_fillapix.py`
- **独立评审人数**：1

## 简介

4×4 棋盘 Fill-a-Pix（Mosaic/Minesweeper-like 3×3 闭邻域计数）交互谜题与 Python 穷举唯一解验证器，内置两道经 2¹⁶ 状态穷举证明解数严格为 1 的原创关卡（P03-1: 8 线索、P03-2: 11 线索）。

## 迭代与独立评审复验（V0–V3）

- **V0**：完成立项登记、文献/需求对照与原型骨架搭建。
- **V1**：完成核心实现与首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审员代码与实验审查。
- **V3**：Reviewer-A 独立复跑 verify_fillapix.py 确认两道关卡唯一解数均为 1 且界面交互逻辑正确，判定 PASS。

## 参考资料

- [Conceptis Puzzles — Fill-a-Pix Rules & Techniques](https://www.conceptispuzzles.com/index.aspx?uri=puzzle/fill-a-pix/rules)
- [Simon Tatham's Portable Puzzle Collection — Mosaic](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/mosaic.html)
- [Wikipedia — Minesweeper & Constraint Satisfaction Puzzles](https://en.wikipedia.org/wiki/Constraint_satisfaction_problem)
