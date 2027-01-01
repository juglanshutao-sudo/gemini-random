# Strimko 4×4 溪流拉丁方约束谜题交互实验室

- **项目 ID**：`strimko-4x4-stream-latin-puzzle-lab--gem104b1--p03`
- **批次 / 槽位**：`20270102-gem-104b1` / `P03`
- **分类**：B · 约束满足与逻辑谜题引擎
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：1

## 项目简介

交互式 4×4 Strimko 溪流拉丁方谜题引擎，强制行、列与连通溪流三重要求，内置回溯唯一解校验器 verify_strimko.py，经验证 ST-1 与 ST-2 两套谜题均满足唯一解（SOLUTIONS=1）。

## V0–V3 迭代与评审修复记录

- **V0**：完成全历史 1,648 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**：完成核心源码、自动化校验脚本与基准实验。
- **V2 独立评审**：独立评审 A（PASS）：verify_strimko.py 独立验证 ST-1 与 ST-2 均严格存在唯一解（SOLUTIONS=1），前端交互冲突提示准确。
- **V3 修复与复验**：通过 V2 复验，保持谜题数据与校验脚本同步。

## 权威参照（≥3）

- [Strimko Official Rules & Stream Latin Square Logic](https://www.strimko.com/)
- [Wikipedia — Latin Square & Constraint Satisfaction](https://en.wikipedia.org/wiki/Latin_square)
- [Donald Knuth — Dancing Links (Exact Cover)](https://arxiv.org/abs/cs/0011047)
