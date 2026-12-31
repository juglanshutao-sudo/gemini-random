# Nagenawa 4×4 区域回路正交交叉谜题实验室

- **项目 ID**：`nagenawa-4x4-loop-region-puzzle-lab--gem52x4--p03`
- **所属批次**：`20261231-gem-52x4`（槽位 `P03`）
- **类别**：B · 逻辑谜题与唯一解求解器
- **入口文件**：`index.html`
- **独立评审份数**：1（状态：已完成 V3）
## 项目概述

经典 Nikoli Nagenawa 4×4 逻辑谜题交互端与穷举唯一解校验器（verify_nagenawa.py），支持格心正交十字交叉（度数为 4）与区域经过格计数约束，NG-1（11 格 1 交叉）与 NG-2（13 格 1 交叉）均经 511 种合法回路穷举验证唯一解（SOLUTIONS=1）。

## V0—V3 迭代与评审修复记录

- **V0**：完成历史 816 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码、单元测试/对照实验与首轮运行验证。
- **V2**：组织 1 名独立只读评审员完成代码、边界条件与统计严谨性审计。
- **V3**：独立评审核验 verify_nagenawa.py 与前端交互规则完全一致，NG-1 与 NG-2 唯一解及交叉格计数复跑全部通过。

## 权威参照

- [Nikoli — Nagenawa Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/)
- [Puzz.link — Nagenawa Online Rules & Editor](https://puzz.link/rules.html?nagenawa)
- [Janko.at — Nagenawa Logic Puzzles](https://www.janko.at/Raetsel/Nagenawa/index.htm)
