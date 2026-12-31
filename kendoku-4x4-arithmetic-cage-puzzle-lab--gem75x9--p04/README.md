# KenDoku / Calcudoku 4×4 算术笼唯一解益智工坊

- **项目编号**：`kendoku-4x4-arithmetic-cage-puzzle-lab--gem75x9--p04`（Batch `20270101-gem-75x9` / `P04`）
- **类别**：B · 唯一解约束满足与数理益智工坊
- **入口文件**：`index.html`
- **独立评审**：1 名独立评审员已完成审阅并复验通过（V3）

## 项目简介

4×4 算术笼拉丁方（KenDoku / Calcudoku）交互益智工坊，支持加减乘除四则笼目标实时校验与逐步提示，配套 Python 回溯验证器（verify_kendoku.py）严格确认 KD-1/KD-2 关卡均满足唯一解（SOLUTIONS=1）。

## V0–V3 迭代记录

- **V0**：完成历史 1,184 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：实测 verify_kendoku.py 验证 KD-1 与 KD-2 均严格 SOLUTIONS=1，四则运算笼校验与拉丁方冲突提示准确。
- **V3**：保持完整实现与验证脚本同步，复核所有四则算术笼约束与唯一解性质无回归。

## 权威参考资料

- [Wikipedia — KenKen / Calcudoku](https://en.wikipedia.org/wiki/KenKen)
- [Tetsuya Miyamoto — KenKen Mathematical Puzzle Rules](https://www.kenkenpuzzle.com/howto/solve)
- [Russell, S. & Norvig, P. — Artificial Intelligence: A Modern Approach (CSP Backtracking)](https://aima.cs.berkeley.edu/)
