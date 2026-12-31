# Shimaguni 4×4 岛国面积涂黑谜题实验室

- **项目编号**：`shimaguni-4x4-island-area-puzzle-lab--gem54z6--p03`
- **所属批次**：`20261231-gem-54z6`（槽位 `P03`）
- **分类**：B · 严格唯一解组合逻辑谜题交互实验室
- **当前阶段**：`V3`（已完成）
- **独立评审份数**：`1`
- **入口文件**：`index.html`

## 项目简介

Nikoli 经典 Shimaguni 4×4 岛国谜题交互实验室，配套全空间 2^16 穷举验证器 verify_shimaguni.py，SG-1 与 SG-2 两关均经严格证明存在唯一解（SOLUTIONS=1）。

## 验证与复测结果

- verify_shimaguni.py 穷举 65,536 状态：SG-1 SOLUTIONS=1 (shaded=[0,1,2,7,8,10,12,14,15])；SG-2 SOLUTIONS=1 (shaded=[0,2,3,4,7,9,10,12,14,15])。

## 迭代与评审修复记录

- **V0**：完成历史 848 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能/算法实现、自测与基准实验。
- **V2**：组织 1 名独立只读评审员进行源码、边界与统计审计。
- **V3**：独立评审员 A 独立执行 2^16 全空间穷举复验 PASS（SG-1 与 SG-2 均严格 SOLUTIONS=1 且前端 checkBoard 规则与验证器完全一致，无缺陷）。

## 权威参照

- [Nikoli Official — Shimaguni (Island Country) Rules](https://www.nikoli.co.jp/en/puzzles/shimaguni/)
- [Puzz.link — Shimaguni Rule Reference](https://puzz.link/rules.html?shimaguni)
- [CSP & Grid Logic Puzzle Solving — Simon Tatham / Nikoli Archive](https://en.wikipedia.org/wiki/Nikoli)
