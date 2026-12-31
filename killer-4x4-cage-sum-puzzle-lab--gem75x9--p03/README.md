# Killer Sudoku 4×4 笼和约束唯一解益智工坊

- **项目编号**：`killer-4x4-cage-sum-puzzle-lab--gem75x9--p03`（Batch `20270101-gem-75x9` / `P03`）
- **类别**：B · 唯一解约束满足与数理益智工坊
- **入口文件**：`index.html`
- **独立评审**：1 名独立评审员已完成审阅并复验通过（V3）

## 项目简介

4×4 杀手数独（Killer Sudoku）交互式益智实验室，支持行列宫互异、虚线笼内无重复与笼和求和实时高亮校验，并附 Python 回溯唯一解验证器（verify_killer4x4.py），实测 KS-1/KS-2 两道题均严格满足 SOLUTIONS=1。

## V0–V3 迭代记录

- **V0**：完成历史 1,184 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：独立运行 verify_killer4x4.py 确认 KS-1 与 KS-2 均为唯一解（SOLUTIONS=1），前端笼边界绘制与冲突反馈准确。
- **V3**：保持完整实现与校验脚本同步，复核两套关卡唯一解与前端高亮逻辑无回归。

## 权威参考资料

- [Wikipedia — Killer Sudoku](https://en.wikipedia.org/wiki/Killer_sudoku)
- [Knuth, D. E. — Dancing Links (Exact Cover & Constraint Satisfaction)](https://arxiv.org/abs/cs/0011047)
- [Simonis, H. — Sudoku as a Constraint Problem](https://www.researchgate.net/publication/228783392_Sudoku_as_a_Constraint_Problem)
