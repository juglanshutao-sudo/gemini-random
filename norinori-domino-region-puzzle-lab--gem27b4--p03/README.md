# Norinori 区域骨牌逻辑益智与唯一解验证实验室

- **项目 ID**：`norinori-domino-region-puzzle-lab--gem27b4--p03`
- **所属批次**：`20261230-gem-27b4`（槽位 `P03`）
- **类别**：`B` — 逻辑益智与组合约束求解验证
- **当前阶段**：`V3`（已完成，独立评审数：1）
- **入口文件**：`index.html`

## 简介

Nikoli 经典 Norinori（每区恰好 2 格涂黑且所有涂黑格构成互不相邻的 1×2 骨牌）交互式谜题实验室，附带 Python 穷举回溯唯一解验证器 verify_norinori.py，实测 2 套内置谜题均满足 SOLUTIONS=1。

## 复现与验证

```bash
python3 verify_norinori.py
```

## V0–V3 迭代与独立评审记录

- **V0**：与历史 416 个项目完成零重叠查重并在 `lab/coordination` 登记。
- **V1**：完成核心实现、单元测试/唯一解校验/12 种子对比实验与图表视觉审查。
- **V2**：完成 1 名独立只读子智能体代码与方法学审计。
- **V3**：独立评审 #1 PASS：verify_norinori.py 实测 2 套谜题均 SOLUTIONS=1 且与前端内嵌解完全一致。

## 权威参照（≥ 3 项）

- [Norinori — Nikoli Official Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/norinori/)
- [Norinori — Wikipedia](https://en.wikipedia.org/wiki/Norinori)
- [Algorithm X / Exact Cover & Backtracking — Knuth (2000)](https://arxiv.org/abs/cs/0011047)
