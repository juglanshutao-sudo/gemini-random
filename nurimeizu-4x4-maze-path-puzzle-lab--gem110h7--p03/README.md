# Nurimeizu 4×4 涂黑迷宫路径逻辑谜题与唯一解验证实验室

- **项目 ID**: `nurimeizu-4x4-maze-path-puzzle-lab--gem110h7--p03`
- **批次**: `20270102-gem-110h7`（槽位 `P03`，类别 `B · 组合约束与唯一解逻辑谜题`）
- **入口文件**: `index.html`
- **探索研发项目**: 否
- **真实需求证据**: 否
- **独立评审人数**: 1 名独立只读子智能体

## 项目概述

交互式 4×4 Nurimeizu（涂黑迷宫）逻辑谜题工作室，配套独立 Python 穷举验证器 verify_nurimeizu.py：强制白格全连通、无 2×2 全白/全黑块、每分区同色、且任意两点间恰有唯一简单路径；两道内置关卡 NM-1/NM-2 均经 65,536 全空间穷举确证 SOLUTIONS=1。

## V0–V3 迭代与独立评审修复记录

- **V0**: 完成全历史 1,744 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**: 完成核心代码、自动化自测/求解器或 12 种子对照实验与图表。
- **V2**: 经 1 名独立只读子智能体代码与统计/视觉审查。
- **V3**: 独立评审直接 PASS；复跑 verify_nurimeizu.py 确认 NM-1（BLACK=[2,4,6,8,10,12]）与 NM-2（BLACK=[1,2,3,7,8,9,11]）均严格满足唯一解 SOLUTIONS=1。

## 权威参照（≥3）

- [Nikoli Puzzle Rules: Nurimeizu (ぬりめいず)](https://www.nikoli.co.jp/en/puzzles/)
- [pzprjs: Nurimeizu Rules & Logic Solver Reference](https://github.com/sabo2/pzprjs)
- [Wikipedia: Nikoli (publisher) — Logic Puzzles](https://en.wikipedia.org/wiki/Nikoli_(publisher))
