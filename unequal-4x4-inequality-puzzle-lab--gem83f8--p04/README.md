# 4×4 不等号拉丁方逻辑谜题实验室 (Unequal / Futoshiki)

- **批次 / 槽位**：`20270101-gem-83f8` / `P04`
- **分类**：Cat B | **探索项目**：否 | **真实需求证据**：否 | **独立评审**：1 名
- **入口文件**：`index.html / verify_unequal.py`
- **当前状态**：已完成（V0 → V3 全周期闭环）

## 项目简介

交互式 4×4 Futoshiki / Unequal 不等号逻辑谜题工作室，配套 Python 回溯求解器穷举确认 2 道题面唯一解（solutions == 1），支持相邻不等号方向实时高亮校验与即时提示。

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心算法/交互界面/安全规则集并完成首轮自动化自测与基准实验。
- **V2**：组织 1 名独立评审员开展代码、实验与安全审查。
- **V3**：独立评审 Reviewer-A 实跑 verify_unequal.py 确认 2 道 4×4 不等号题面严格唯一解（OK: verified 2 unique-solution 4x4 Unequal puzzles.），不等号约束与界面逻辑一致。

## 参考资料

- [Simon Tatham's Portable Puzzle Collection — Unequal](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/unequal.html)
- [Wikipedia — Futoshiki](https://en.wikipedia.org/wiki/Futoshiki)
- [CSPLib — Constraint Satisfaction Problem Library](https://www.csplib.org/)
