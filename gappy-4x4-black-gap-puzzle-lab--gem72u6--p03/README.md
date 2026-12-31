# Gappy 4×4 黑格间距逻辑谜题与唯一解验证实验室

- **批次 / 槽位**：`20261231-gem-72u6` / `P03`
- **分类**：B · 组合逻辑谜题与唯一解求解器实验室
- **状态**：已完成（`V3`）
- **独立评审数**：1 名
- **入口文件**：`index.html`

## 项目简介

Nikoli 风格 Gappy 4×4 逻辑谜题交互棋盘与 Python 穷举唯一解验证器：每行每列恰好 2 个黑格、黑格禁止 8 邻接（含对角）且满足行列间距线索；内置 GP-1/GP-2 两道严格唯一解（SOLUTIONS=1）关卡。

## 实测验证结果

python3 verify_gappy.py 实测 GP-1、GP-2 均为 SOLUTIONS=1。

## 独立评审与 V3 修复记录

- **V2 独立评审**：独立评审员 A 评 PASS（通过）：核验 8 邻接禁碰约束、行列间距校验及 GP-1/GP-2 唯一解（SOLUTIONS=1）完全一致。
- **V3 修复与复验**：保留 V1 稳定核心，完成元数据、README 与目录归档复核。

## 参考资料

- [Puzzle Baron / Logic Puzzles — Gappy Rules & Variants](https://www.janko.at/Raetsel/Abstand/index.htm)
- [Knuth, D. E. — Dancing Links & Exact Cover / Constraint Satisfaction](https://arxiv.org/abs/cs/0011047)
- [Wikipedia — Constraint Satisfaction Problem](https://en.wikipedia.org/wiki/Constraint_satisfaction_problem)
