# Double Choco 4×4 双色巧克力全等分割谜题实验室

- **项目 ID**：`dbchoco-4x4-double-choco-puzzle-lab--gem104b1--p04`
- **批次 / 槽位**：`20270102-gem-104b1` / `P04`
- **分类**：B · 约束满足与逻辑谜题引擎
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：1

## 项目简介

交互式 4×4 Double Choco 逻辑谜题工作室，要求将棋盘划分为若干区域，每区域内的白格与棕格连通块在旋转/翻转下严格全等且面积匹配提示数；verify_dbchoco.py 验证 DC-1 与 DC-2 均严格存在唯一解（SOLUTIONS=1）。

## V0–V3 迭代与评审修复记录

- **V0**：完成全历史 1,648 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**：完成核心源码、自动化校验脚本与基准实验。
- **V2 独立评审**：独立评审 A（PASS）：二面体群 D4 同构判定与连通分量校验严格正确，DC-1/DC-2 均通过唯一解验证（SOLUTIONS=1）。
- **V3 修复与复验**：通过 V2 复验，保持谜题与校验器完全一致。

## 权威参照（≥3）

- [Nikoli / pzprjs — Double Choco Puzzle Rules](https://puzz.link/rules.html?dbchoco)
- [Puzz.link — Double Choco Interactive Reference](https://puzz.link/p?dbchoco)
- [Wikipedia — Polyomino Congruence & Tiling](https://en.wikipedia.org/wiki/Polyomino)
