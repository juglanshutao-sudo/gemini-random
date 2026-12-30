# Thermometers 温度计水银填充逻辑益智与唯一解验证实验室

- **项目 ID**：`thermometers-mercury-fill-puzzle-lab--gem27b4--p04`
- **所属批次**：`20261230-gem-27b4`（槽位 `P04`）
- **类别**：`B` — 逻辑益智与组合约束求解验证
- **当前阶段**：`V3`（已完成，独立评审数：1）
- **入口文件**：`index.html`

## 简介

经典 Thermometers 温度计水银连续前缀填充逻辑益智实验室，支持行列计数实时核验与可视化玻璃管渲染，附带 Python 穷举唯一解验证器 verify_thermometers.py，实测 2 套谜题均满足 SOLUTIONS=1。

## 复现与验证

```bash
python3 verify_thermometers.py
```

## V0–V3 迭代与独立评审记录

- **V0**：与历史 416 个项目完成零重叠查重并在 `lab/coordination` 登记。
- **V1**：完成核心实现、单元测试/唯一解校验/12 种子对比实验与图表视觉审查。
- **V2**：完成 1 名独立只读子智能体代码与方法学审计。
- **V3**：独立评审 #1 PASS：水银前缀连续约束与行列计数验证准确，verify_thermometers.py 实测 2 套谜题均 SOLUTIONS=1。

## 权威参照（≥ 3 项）

- [Thermometers Puzzle Rules — Puzzle Baron / BrainBashers](https://www.brainbashers.com/thermometershelp.asp)
- [Constraint Satisfaction Problem — Wikipedia](https://en.wikipedia.org/wiki/Constraint_satisfaction_problem)
- [Logic Puzzles & Nikoli-style Grid Deductions — Simon Tatham's Portable Puzzle Collection](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/)
