# Fillmat 4×4 矩形面积剖分谜题与 307 全空间校验实验室

- **项目 ID**: `fillmat-4x4-rectangle-area-puzzle-lab--gem109g6--p04`
- **批次 / 槽位**: `20270102-gem-109g6` / `P04`
- **类别**: `B` (组合谜题与唯一解验证)
- **入口文件**: `index.html`
- **独立评审人数**: `1`
- **当前阶段**: `V3 (已完成)`

## 项目概述

交互式 4×4 Fillmat 矩形面积剖分谜题工作室（每个同值连通块必须构成面积等于该数字的实心矩形且相邻矩形面积互异），附带 Python 穷举验证器枚举全部 307 种合法 4×4 剖分并验证 FM-1/FM-2 唯一解。

## V0—V3 迭代记录

- **V0**: 完成全历史 1,728 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**: 实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**: 组织 1 名独立只读子智能体评审，逐行核查算法保真度、安全边界与统计严谨性。
- **V3**: 应用独立评审修复：在切换题面、重置与揭示唯一解时自动重置 #status 提示条，复验 FM-1 与 FM-2 均唯一命中且与全部 307 种合法剖分一致。

## 权威参照

- [Janko Puzzle Archive: Fillmat Rules](https://www.janko.at/Raetsel/Fillmat/index.htm)
- [Nikoli: Shikaku & Rectangle Partition Puzzles](https://www.nikoli.co.jp/en/puzzles/shikaku/)
- [Wikipedia: Polyomino & Grid Tiling](https://en.wikipedia.org/wiki/Tessellation)
