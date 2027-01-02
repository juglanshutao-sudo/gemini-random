# Heyabon 4×4 房间涂黑逻辑谜题与唯一解验证实验室

- **项目编号**：`heyabon-4x4-room-shading-puzzle-lab--gem106d3--p03`（Batch 106 / `20270102-gem-106d3` / `P03`）
- **类别**：`B` — 经典逻辑谜题与唯一解验证实验室
- **入口文件**：`index.html`
- **探索研发项目**：否（1 名独立评审）
- **真实需求证据**：否
- **当前状态**：`V3 已完成`

## 项目概述

实现 Nikoli 风格 Heyabon 4×4 房间涂黑逻辑谜题交互棋盘与回溯唯一解校验器，内置 HB-1（黑格 [3,5,10,12,15]）与 HB-2（黑格 [3,4,10,12,15]）两道经穷举证实唯一解的关卡。

## V0—V3 迭代记录

1. **V0**：完成全历史 1,680 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2（独立评审）**：独立评审 A（PASS）确认 HB-1 与 HB-2 约束规则、白格连通性与唯一解穷举验证逻辑严谨无误。
4. **V3（修复与复验）**：复跑 verify_heyabon.py 确认 HB-1 与 HB-2 均严格为 SOLUTIONS=1，保持零回归。

## 权威参照（≥3）

- [Nikoli Official Puzzle Rules — Heyawake & Room-Shading Variants](https://www.nikoli.co.jp/en/puzzles/heyawake/)
- [janko.at — Logic Puzzles Archive (Heyabon / Heyawake Family)](https://www.janko.at/Raetsel/)
- [Holzer & Ruepp (2007) — The Troubles of Interior Design: NP-Completeness of Heyawake](https://link.springer.com/chapter/10.1007/978-3-540-72914-3_18)
