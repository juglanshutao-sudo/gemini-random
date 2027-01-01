# 黑影克隆 (Kuroclone 4×4) 区域全等涂黑逻辑谜题实验室

- **项目编号**：`kuroclone-4x4-mirror-shape-puzzle-lab--gem90m5--p03`（批次 `20270101-gem-90m5` · 槽位 `P03`）
- **分类**：B · 逻辑谜题与博弈实验
- **配额标签**：常规工程/研究项目
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审 1 次）

## 简介

4×4 黑影克隆逻辑谜题交互端与 Python 精确回溯求解器（verify_kuroclone.py），验证 KCL-1、KCL-2 关卡在同区域黑块全等（允许旋转/翻转）与无 2×2 全黑约束下的唯一解。

## 迭代与独立评审修复（V0 → V3）

- **V0**：去重立项、收集 ≥3 个真实权威参照并确定验证指标。
- **V1**：实现完整程序/实验脚本并运行初始测试与基准采集。
- **V2**：完成 1 份独立评审核查。
- **V3**：独立评审直接 PASS；复验 verify_kuroclone.py 确认 KCL-1 与 KCL-2 均严格存在唯一解且规则校验零冲突。

## 权威参照

- [Nikoli / Puzzle Rules — Kuroclone Specification](https://puzz.link/rules.html?kuroclone)
- [Puzz.link Open-Source Logic Puzzle Engine](https://github.com/robx/pzprjs)
- [GMPuzzles — Shading & Polyomino Congruence Rules](https://www.gmpuzzles.com/blog/)
