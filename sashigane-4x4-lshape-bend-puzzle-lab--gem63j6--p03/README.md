# Sashigane 4×4 L 型折尺分区逻辑谜题实验室

- **项目 ID**：`sashigane-4x4-lshape-bend-puzzle-lab--gem63j6--p03`
- **所属批次**：`20261231-gem-63j6`（槽位 `P03`）
- **类别**：B · 逻辑谜题与唯一解约束求解实验室
- **入口文件**：`index.html`
- **独立评审人数**：1

## 项目简介

交互式 4×4 Nikoli Sashigane 折尺分区逻辑谜题与穷举验证器 verify_sashigane.py。棋盘须划分为互不重叠的 1 格宽 L 型区域，满足拐点圆圈面积提示与末端箭头指向约束。两道内置关卡 SG-1 与 SG-2 均经完整回溯求解验证唯一解（SOLUTIONS=1），前端 validateBoard 逻辑与 Python 求解器逐格一致。

## V0–V3 迭代与评审记录

- **V0**：完成历史 992 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证与首轮自检。
- **V2**：独立评审员 A 评 APPROVE：核验 verify_sashigane.py 两道关卡均严格唯一解（SOLUTIONS=1），前端 L 型合法性与箭头/拐点线索校验与求解器完全一致。
- **V3**：完成元数据标准化与合规校验。

## 参考资料

- [Nikoli — Sashigane Official Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/sashigane/)
- [Puzz.link — Sashigane Rules & Interactive Reference](https://puzz.link/rules.html?sashigane)
- [Knuth, D. E. (2018) — The Art of Computer Programming Vol. 4B, Exact Cover & Backtracking](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
