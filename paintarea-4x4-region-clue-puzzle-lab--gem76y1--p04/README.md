# Paintarea (LITS/区域着色) 4×4 约束唯一解益智工坊

- **批次与槽位**：`20270101-gem-76y1` / `P04`
- **类别**：B（唯一解逻辑益智与约束求解）
- **状态**：已完成（V0–V3）
- **独立评审数**：1
## 项目概述

4×4 Paintarea 区域整块着色数字线索谜题交互工坊，结合精确回溯脚本严格验证 PA-1 与 PA-2 均为全局唯一解（SOLUTIONS=1）。

## 验证与复验结果

verify_paintarea.py 精确回溯验证通过：PA-1 SOLUTIONS=1、PA-2 SOLUTIONS=1；独立评审 PASS。

## V3 独立评审修复记录

独立评审确认两关均满足唯一解约束与交互一致性，V3 完成归档。

## 权威参照（≥3）

- [Paintarea (Nuri-Maze / Region Shading) — Nikoli](https://www.nikoli.co.jp/en/puzzles/)
- [Simon Tatham's Portable Puzzle Collection (Design Notes)](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/)
- [Constraint Satisfaction Problems — Russell & Norvig (AIMA)](https://aima.cs.berkeley.edu/)
