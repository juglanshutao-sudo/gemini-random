# Double Back 4×4 双访区域单回路谜题实验室

- **项目编号**：`double-back-4x4-region-loop-puzzle-lab--gem45q6--p04`（Batch `20261231-gem-45q6` / `P04`）
- **分类**：B — 唯一解组合逻辑谜题与求解器实验室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

Double Back 4×4 哈密顿单回路逻辑谜题交互沙盒，要求单闭合正交回路遍历全部 16 格并恰好进入每个粗线区域 2 次，内置两道经 verify_double_back.py 穷举验证唯一解（SOLUTIONS=1）的关卡。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 704 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V2 独立评审 #1 直接通过（PASS）；verify_double_back.py 确认 4×4 网格全部 6 条哈密顿回路中 DB-1 与 DB-2 各仅存在 1 个合法解（SOLUTIONS=1）。

## 权威参考（≥3）

- [GMPuzzles: Double Back Rules & Examples](https://www.gmpuzzles.com/blog/double-back-rules-and-info/)
- [Nikoli / Puzzle Wiki: Double Back Loop Specification](https://puzz.link/rules.html?doubleback)
- [Wikipedia: Hamiltonian Path & Cycle on Grid Graphs](https://en.wikipedia.org/wiki/Hamiltonian_path)
