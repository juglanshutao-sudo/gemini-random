# Four Winds 四风 4×4 正交射线填充谜题交互与唯一解验证实验室

- **项目编号**：`P03` (`four-winds-4x4-ray-fill-puzzle-lab--gem66n9--p03`)
- **所属批次**：`20261231-gem-66n9`
- **分类**：B · 离散逻辑谜题与唯一解求解验证器
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

经典 Nikoli Four Winds（四风）4×4 正交射线填充逻辑谜题交互实验室，附独立 Python 穷举回溯唯一解验证器 verify_four_winds.py，实测 FW-1 与 FW-2 两道关卡均为严格唯一解（SOLUTIONS=1），前后端线索与解集逐项一致。

## 迭代与独立评审记录

- **V0**：完成历史 1,040 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/验证脚本或 12 种子多基线实验。
- **V2**：独立评审员 A 评 PASS：运行 verify_four_winds.py 确认 FW-1/FW-2 均严格 SOLUTIONS=1，核验 index.html 线索与 checkBoard() 正交连续射线及全覆盖判定准确无误。
- **V3**：复跑 verify_four_winds.py 确认 2/2 关卡唯一解通过，归档前后端一致映射。

## 权威参照（≥3）

- [Nikoli — Four Winds (Wall Logic) Official Rules](https://www.nikoli.co.jp/en/puzzles/)
- [Simon Tatham's Portable Puzzle Collection — Constraint Logic Design Notes](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/)
- [Knuth, D. E. (2000) — Dancing Links & Exact Cover Backtracking](https://arxiv.org/abs/cs/0011047)
