# 冰仓滑径 (Icebarn 4×4) 单向箭头与冰面直行逻辑谜题实验室

- **项目编号**：`icebarn-4x4-sliding-path-puzzle-lab--gem89l4--p03`（Batch `20270101-gem-89l4` / 槽位 `P03`）
- **类别**：B — 确定性唯一解逻辑谜题实验室
- **当前阶段**：`V3`（已完成，独立评审：1 名）
- **入口文件**：`index.html`

## 概述
4×4 Nikoli 风格 Icebarn 滑行路径逻辑谜题交互实验室，附带 Python 精确回溯求解验证器（IB-1 唯一解路径长 16，IB-2 唯一解路径长 11，均严格验证 SOLUTIONS=1）。V3 对齐了前端 JS 与后端 Python 的出口方向 endDir 约束及 4×4 越界坐标校验。

## 迭代记录（V0 → V3）
- **V0**：完成历史 1,408 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成核心实现与可复现验证脚本运行。
- **V2**：组织 1 名独立只读子智能体评审。
- **V3**：根据独立评审意见，在前端 validatePath() 中补齐 4×4 网格边界检查与出口格驶入方向 endDir 强校验，彻底消除 JS/Python 判题口径差异，并通过 Python 与 Node VM 双重复验。

## 参考资料
- [Nikoli — Icebarn Puzzle Official Rules](https://www.nikoli.co.jp/en/puzzles/icebarn/)
- [puzz.link — Icebarn Interactive Solver & Rules Specification](https://puzz.link/rules.html?icebarn)
- [Knuth, D. E. (2020) — The Art of Computer Programming, Vol. 4B (Backtracking & Exact Path Search)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
