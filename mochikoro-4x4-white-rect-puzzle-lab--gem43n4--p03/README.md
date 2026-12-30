# Mochikoro（麻糬方格）4×4 白色矩形逻辑谜题实验室

- **项目编号**：`mochikoro-4x4-white-rect-puzzle-lab--gem43n4--p03`（Batch `20261231-gem-43n4` / `P03`）
- **分类**：B — 经典逻辑谜题可验证实验室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

交互式 4×4 Mochikoro 逻辑谜题，包含白格矩形岛约束、对角连通性、禁止 2×2 黑块及 Python 精确回溯唯一解验证脚本（MC-1/MC-2 均验证 SOLUTIONS=1）。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 672 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V2 独立评审 #1 通过（PASS）；verify_mochikoro.py 确认 MC-1/MC-2 唯一解。

## 权威参考（≥3）

- [Nikoli Official Rules: Mochikoro Puzzle](https://www.nikoli.co.jp/en/puzzles/)
- [GMPuzzles: Mochikoro Rules and Examples](https://www.gmpuzzles.com/blog/mochikoro-rules-and-info/)
- [Wikipedia: Logic Puzzle Constraint Satisfaction](https://en.wikipedia.org/wiki/Nikoli_(publisher))
