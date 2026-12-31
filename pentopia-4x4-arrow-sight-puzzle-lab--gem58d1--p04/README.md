# Pentopia 4×4 箭头视线逻辑谜题与唯一解验证实验室

- **项目 ID**：`pentopia-4x4-arrow-sight-puzzle-lab--gem58d1--p04`
- **所属批次**：`20261231-gem-58d1`（槽位 `P04`）
- **分类**：B · 逻辑谜题交互实验室与唯一解穷举验证器
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）｜**独立评审人次**：`1`

## 项目简介

纯前端 4×4 Pentopia 风格最近黑格箭头视线逻辑谜题实验室，附带 Python 穷举验证器 `verify_pentopia.py`，内置两道题盘（PT-1 与 PT-2），支持实时射线约束诊断与唯一解核验（SOLUTIONS=1）。

## 实测与验收结果

- `python3 verify_pentopia.py` 实测 `PT-1: SOLUTIONS=1`、`PT-2: SOLUTIONS=1`。

## 迭代记录（V0 → V3）

- **V0**：完成历史 912 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 审核 PASS：运行 `verify_pentopia.py` 独立证实 PT-1 与 PT-2 均为 SOLUTIONS=1，最近黑格方向判定与交互校验逻辑一致。
- **V3**：完成回归复验与文档归档，PT-1/PT-2 唯一解校验全部通过。

## 权威参照（≥ 3 项）

- [Grandmaster Puzzles — Pentopia Rules & Examples](https://www.gmpuzzles.com/blog/pentopia-rules-and-info/)
- [Logic Masters Deutschland — Pentopia Puzzle Genre](https://logic-masters.de/Raetselportal/Suche/erweitert.php?tag=Pentopia)
- [Puzzle Square JP — Arrow Sight & Polyomino Placement Puzzles](https://puzsq.logicpuzzle.app/)
