# 修学旅馆 (Shugaku 4×4) 枕被床位与走廊连通逻辑谜题实验室

- **项目编号**：`shugaku-4x4-pillar-corridor-puzzle-lab--gem90m5--p04`（批次 `20270101-gem-90m5` · 槽位 `P04`）
- **分类**：B · 逻辑谜题与博弈实验
- **配额标签**：常规工程/研究项目
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审 1 次）

## 简介

4×4 修学旅馆逻辑谜题交互端与 Python 精确求解器（verify_shugaku.py），校验柱子周围枕头计数、1×2 枕被配对、走廊单连通及无 2×2 走廊块约束，SG-1/SG-2 均为唯一解。

## 迭代与独立评审修复（V0 → V3）

- **V0**：去重立项、收集 ≥3 个真实权威参照并确定验证指标。
- **V1**：实现完整程序/实验脚本并运行初始测试与基准采集。
- **V2**：完成 1 份独立评审核查。
- **V3**：独立评审直接 PASS；复验 verify_shugaku.py 确认 SG-1、SG-2 唯一解与走廊单连通验证通过。

## 权威参照

- [Nikoli — Shugaku Official Rules](https://www.nikoli.co.jp/en/puzzles/shugaku/)
- [Puzz.link — Shugaku Rule Reference](https://puzz.link/rules.html?shugaku)
- [Erik Demaine et al., Nikoli Puzzle Complexity Survey](https://erikdemaine.org/papers/)
