# Tatebo (竖柱/横白) 4×4 逻辑谜题实验室

- **项目编号**: `tatebo-4x4-vertical-bar-puzzle-lab--gem79b4--p03`
- **所属批次**: `20270101-gem-79b4` (`P03`, 类别 `B`)
- **探索研发**: 否 | **真实需求证据**: 否 | **独立评审数**: 1

## 项目简介
4×4 Tatebo 逻辑谜题交互盘面与精确穷举求解器，所有预设盘面经 Python 独立脚本穷举 2¹⁶ 状态证明存在唯一解。

## 验证与运行方式
- 入口文件: `index.html / verify_tatebo.py`
- 验证命令: `python3 verify_tatebo.py (TB-1/TB-2 均严格 SOLUTIONS=1)`

## V2 独立评审与 V3 修复复验
Reviewer-A 审阅结论 PASS_WITH_FIX → V3 已按 sols.length === 1 / 0 / >1 细化求解状态提示并复验通过。

## 权威参照
- [Nikoli — Tatebo (タテボーヨコボー) Rules](https://www.nikoli.co.jp/en/puzzles/)
- [Puzz.link — Tatebo Interactive Rules & Variants](https://puzz.link/rules.html?tateyoko)
- [Simon Tatham's Portable Puzzle Collection (Constraint Design)](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/)
