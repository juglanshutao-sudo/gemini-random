# Ring-Ring 4×4 轴对齐矩形环路谜题实验室

- **项目 ID**：`ringring-4x4-rectangle-loop-puzzle-lab--gem52x4--p04`
- **所属批次**：`20261231-gem-52x4`（槽位 `P04`）
- **类别**：B · 逻辑谜题与唯一解求解器
- **入口文件**：`index.html`
- **独立评审份数**：1（状态：已完成 V3）
## 项目概述

Ring-Ring 4×4 矩形环路覆盖谜题交互界面与精确回溯求解器（verify_ringring.py），严格校验禁黑格、无共边、无角点/T型重叠且全白格覆盖，内置关卡 RR-1 与 RR-2 均验证 SOLUTIONS=1（各含 2 个矩形环路与 6 个黑格）。

## V0—V3 迭代与评审修复记录

- **V0**：完成历史 816 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码、单元测试/对照实验与首轮运行验证。
- **V2**：组织 1 名独立只读评审员完成代码、边界条件与统计严谨性审计。
- **V3**：独立评审复核前端矩形合法性判定与 verify_ringring.py 回溯空间完全一致，RR-1 与 RR-2 唯一解验证通过。

## 权威参照

- [Puzz.link — Ring-Ring Puzzle Rules](https://puzz.link/rules.html?ringring)
- [GMPuzzles — Ring-Ring Rules & Archive](https://www.gmpuzzles.com/blog/ring-ring-rules-and-info/)
- [Janko.at — Ring-Ring Logic Puzzles](https://www.janko.at/Raetsel/Ring-Ring/index.htm)
