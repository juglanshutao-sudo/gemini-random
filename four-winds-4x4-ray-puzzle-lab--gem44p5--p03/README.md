# Four Winds（四风射线）4×4 正交延伸逻辑谜题实验室

- **项目编号**：`four-winds-4x4-ray-puzzle-lab--gem44p5--p03`（Batch `20261231-gem-44p5` / `P03`）
- **分类**：B — 唯一解组合逻辑谜题与求解器实验室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

Nikoli 经典 Four Winds（Eminent Domain）4×4 逻辑谜题交互沙盒，内置两道经 Python 回溯求解器严格证明唯一解（SOLUTIONS=1）的关卡与实时射线冲突检测。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 688 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #1 意见移除冗余 sol 字段与未使用的 seen Set，并将关卡切换按钮改为显式 getElementById('b0'/'b1') 绑定；verify_four_winds.py 复验 FW-1/FW-2 均 SOLUTIONS=1。

## 权威参考（≥3）

- [Nikoli Official: Four Winds (Eminent Domain) Rules](https://www.nikoli.co.jp/en/puzzles/)
- [Puzzle Baron / Logic Masters: Four Winds Specification](https://www.janko.at/Raetsel/FourWinds/index.htm)
- [D. E. Knuth, The Art of Computer Programming Vol. 4B (Backtracking)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
