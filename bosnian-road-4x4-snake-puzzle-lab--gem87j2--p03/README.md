# P03 — 波斯尼亚之路 (Bosnian Road 4×4) 蛇形闭环逻辑谜题实验室

- **项目 ID**: `bosnian-road-4x4-snake-puzzle-lab--gem87j2--p03`
- **批次**: `20270101-gem-87j2` | **分类**: `B` (组合逻辑谜题与唯一解求解实验室) | **状态**: `已完成 (V3)`
- **入口文件**: `index.html` | **独立评审**: `1 名`

## 概述

纯本地 4×4 Bosnian Road 逻辑谜题交互工作室及 Python 穷举唯一解验证器（verify_bosnian_road.py），内置 2 道经穷举证明唯一解的关卡（BR-1 与 BR-2 均 SOLUTIONS=1），支持 8 邻域计数实时高亮、2×2 禁块检测与环路连通性校验。

## 验证与 V3 迭代记录

- **实测验证**: verify_bosnian_road.py 实测 BR-1 SOLUTIONS=1 (12格闭环), BR-2 SOLUTIONS=1 (12格闭环)。
- **V3 修复与复验**: 经独立评审运行 verify_bosnian_road.py 复验 BR-1 与 BR-2 均严格满足唯一解与无 2×2 禁块约束（Pass）。

## 参考来源

- [Nikoli / Logic Masters Deutschland — Bosnian Road (Bosnische Straße) Rules](https://logic-masters.de/Raetselportal/Suche/erweitert.php)
- [World Puzzle Federation (WPF) — Puzzle GP Instruction Booklets](https://gp.worldpuzzle.org/)
- [GMPuzzles — Loop & Shading Logic Puzzle Taxonomy](https://www.gmpuzzles.com/blog/)
