# Str8ts 4×4 连续数字舱室逻辑谜题与唯一解验证实验室

- **项目 ID**：`str8ts-4x4-compartment-puzzle-lab--gem73v7--p03`
- **批次 / 槽位**：`20261231-gem-73v7` / `P03`
- **分类**：B · 组合逻辑谜题与唯一解求解器实验室
- **入口文件**：`index.html`
- **独立评审人数**：1 名

## 项目简介与实测结果

Str8ts 4×4 连续数字舱室逻辑谜题交互棋盘与 Python 穷举唯一解验证器（verify_str8ts.py）：行列数字无重复（含黑格内已知数）且每个连续白格舱室构成无缺口顺子；内置 ST-1/ST-2 两道唯一解关卡（SOLUTIONS=1）。

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,152 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS（通过）：核验 ST-1 与 ST-2 均严格 SOLUTIONS=1，且 Python 验证器与前端 JS 规则及关卡数据完全同步。
- **V3**：保留 V1 稳定核心，补充完整项目元数据、README 与全库目录归档。

## 权威参照（≥ 3 项）

- [Str8ts Official Rules — Andrew Stuart / Syndicated Puzzles](https://www.str8ts.com/)
- [Wikipedia — Str8ts](https://en.wikipedia.org/wiki/Str8ts)
- [Knuth, D. E. — Dancing Links & Exact Cover](https://arxiv.org/abs/cs/0011047)
