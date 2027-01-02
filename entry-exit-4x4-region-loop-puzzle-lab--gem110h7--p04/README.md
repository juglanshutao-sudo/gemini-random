# Entry-Exit 4×4 分区进出单回路谜题与唯一解验证实验室

- **项目 ID**: `entry-exit-4x4-region-loop-puzzle-lab--gem110h7--p04`
- **批次**: `20270102-gem-110h7`（槽位 `P04`，类别 `B · 组合约束与唯一解逻辑谜题`）
- **入口文件**: `index.html`
- **探索研发项目**: 否
- **真实需求证据**: 否
- **独立评审人数**: 1 名独立只读子智能体

## 项目概述

交互式 4×4 Entry-Exit（分区进出回路）逻辑谜题，要求单条全格哈密顿回路恰好进出每个分区一次且不自交；配套 verify_entry_exit.py 回溯穷举求解器验证 EE-1 与 EE-2 两道关卡严格满足 SOLUTIONS=1。

## V0–V3 迭代与独立评审修复记录

- **V0**: 完成全历史 1,744 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**: 完成核心代码、自动化自测/求解器或 12 种子对照实验与图表。
- **V2**: 经 1 名独立只读子智能体代码与统计/视觉审查。
- **V3**: 独立评审直接 PASS；复跑 verify_entry_exit.py 确认 EE-1 与 EE-2 均满足全格哈密顿单回路且每分区恰一次进出的唯一解（SOLUTIONS=1）。

## 权威参照（≥3）

- [GMPuzzles: Entry-Exit Logic Puzzle Rules](https://www.gmpuzzles.com/blog/category/loop/entry-exit/)
- [Puzz.link: Entry-Exit Interactive Rule Spec](https://puzz.link/rules.html?entryexit)
- [Wikipedia: Hamiltonian path problem](https://en.wikipedia.org/wiki/Hamiltonian_path_problem)
