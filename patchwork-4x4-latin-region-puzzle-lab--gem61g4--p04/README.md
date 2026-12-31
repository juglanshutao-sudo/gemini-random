# Patchwork 4×4 拉丁分区唯一解逻辑谜题实验室

- **项目编号**：`patchwork-4x4-latin-region-puzzle-lab--gem61g4--p04`（批次 `20261231-gem-61g4` · 槽位 `P04`）
- **分类**：B · 唯一解离散逻辑谜题与动力系统实验室
- **入口文件**：`index.html`
- **独立评审数**：1
- **当前阶段**：V3（已完成）
## 项目概述

实现 4×4 Patchwork 逻辑谜题（每行、每列及每个不规则四格拼块区域内数字 1..4 恰好各出现一次），内置 PW-1 与 PW-2 两关经 Python 回溯校验器证明 `SOLUTIONS=1` 的唯一解关卡，支持点击填数与实时行列/分区冲突提示。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 960 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/基准验证与图表生成。
- **V2**：独立评审员 A 评定 PASS：PW-1 与 PW-2 经回溯验证均为唯一解（`SOLUTIONS=1`），前端行、列与 4 拼块分区约束校验完整准确，无阻断缺陷。
- **V3**：复验 `verify_patchwork.py` 确认两关唯一解输出稳定，保持干净实现与完整元数据交付。

## 权威参考资料

- [Janko Puzzle Archive — Jigsaw / Patchwork Latin Region Puzzles](https://www.janko.at/Raetsel/Sudoku/Chaos/index.htm)
- [Knuth, D. E. (2000) — Dancing Links (DLX) for Exact Cover Puzzles](https://arxiv.org/abs/cs/0011047)
- [World Puzzle Federation — Logic Puzzle Standards](https://www.worldpuzzle.org/)
