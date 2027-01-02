# Campixu 4×4 数织分区逻辑谜题与穷举唯一解实验室

- **项目 ID**: `campixu-4x4-nonogram-region-puzzle-lab--gem109g6--p03`
- **批次 / 槽位**: `20270102-gem-109g6` / `P03`
- **类别**: `B` (组合谜题与唯一解验证)
- **入口文件**: `index.html`
- **独立评审人数**: `1`
- **当前阶段**: `V3 (已完成)`

## 项目概述

结合 Nonogram 行列连续段线索与 Campixu 区域混合约束（每个粗框区域至少含 1 涂黑格与 1 留白格）的 4×4 交互谜题实验室，附带 Python 2^16 全状态空间穷举校验器（CP-1 与 CP-2 均实测 unique=1）。

## V0—V3 迭代记录

- **V0**: 完成全历史 1,728 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**: 实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**: 组织 1 名独立只读子智能体评审，逐行核查算法保真度、安全边界与统计严谨性。
- **V3**: 应用独立评审修复：在切题、清空、提示与揭示唯一解时同步重置 #status 状态栏避免残留旧反馈，并清理 verify_campixu.py 中过时的 2×2 注释。

## 权威参照

- [Nikoli / Puzzle Rules: Campixu (Nonogram + Regions)](https://www.janko.at/Raetsel/Campixu/index.htm)
- [Wikipedia: Nonogram](https://en.wikipedia.org/wiki/Nonogram)
- [CSP / Backtracking Puzzle Verification (Russell & Norvig)](https://aima.cs.berkeley.edu/)
