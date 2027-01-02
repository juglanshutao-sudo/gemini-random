# Signpost 4×4 有向哈密顿路径谜题与唯一解验证实验室

- **项目编号**：`signpost-4x4-directed-path-puzzle-lab--gem106d3--p04`（Batch 106 / `20270102-gem-106d3` / `P04`）
- **类别**：`B` — 经典逻辑谜题与唯一解验证实验室
- **入口文件**：`index.html`
- **探索研发项目**：否（1 名独立评审）
- **真实需求证据**：否
- **当前状态**：`V3 已完成`

## 项目概述

实现 Simon Tatham 风格 Signpost 4×4 有向箭头哈密顿路径谜题交互盘面与 Python 唯一解求解器，内置 SP-1 与 SP-2 两道唯一解关卡，支持实时连线合法性检查与提示。

## V0—V3 迭代记录

1. **V0**：完成全历史 1,680 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2（独立评审）**：独立评审 A（PASS）确认 SP-1/SP-2 方向射线约束与起终点唯一解验证准确无误。
4. **V3（修复与复验）**：复跑 verify_signpost.py 确认 SP-1 与 SP-2 均为 SOLUTIONS=1，路径连贯完整。

## 权威参照（≥3）

- [Simon Tatham's Portable Puzzle Collection — Signpost](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/signpost.html)
- [Garey & Johnson — Computers and Intractability (Directed Hamiltonian Path)](https://en.wikipedia.org/wiki/Hamiltonian_path_problem)
- [Knuth, D. E. — The Art of Computer Programming Vol. 4B (Backtracking)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
