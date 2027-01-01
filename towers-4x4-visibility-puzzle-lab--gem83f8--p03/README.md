# 4×4 摩天楼可见度逻辑谜题实验室 (Towers / Skyscrapers)

- **批次 / 槽位**：`20270101-gem-83f8` / `P03`
- **分类**：Cat B | **探索项目**：否 | **真实需求证据**：否 | **独立评审**：1 名
- **入口文件**：`index.html / verify_towers.py`
- **当前状态**：已完成（V0 → V3 全周期闭环）

## 项目简介

交互式 4×4 拉丁方摩天楼可见度谜题与 Python 精确回溯唯一解验证器，内置 2 道经穷举核验（solutions == 1）的 4×4 题面，实时校验行列拉丁方约束与四向可见楼层计数。

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心算法/交互界面/安全规则集并完成首轮自动化自测与基准实验。
- **V2**：组织 1 名独立评审员开展代码、实验与安全审查。
- **V3**：独立评审 Reviewer-A 实跑 verify_towers.py 验证 2 道 4×4 谜题严格唯一解（OK: verified 2 unique-solution 4x4 Towers puzzles.）且交互网格校验无误。

## 参考资料

- [Simon Tatham's Portable Puzzle Collection — Towers](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/towers.html)
- [BrainBashers — Skyscrapers Logic Puzzles](https://www.brainbashers.com/skyscrapers.asp)
- [Wikipedia — Latin Square](https://en.wikipedia.org/wiki/Latin_square)
