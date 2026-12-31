# Square Jam 4×4 矩形划分逻辑谜题与唯一解约束验证实验室

- **项目编号**：`square-jam-4x4-rectangle-puzzle-lab--gem65m8--p03`
- **所属批次**：`20261231-gem-65m8`（槽位 `P03`）
- **类别**：B · 逻辑谜题、组合博弈与唯一解约束验证实验室
- **入口文件**：`index.html`
- **独立评审数**：1

## 项目简介

源自 Nikoli 规则的 Square Jam 4×4 矩形划分交互谜题与 Python 回溯唯一解验证器（verify_squarejam.py），要求以正方形块铺满网格、无四方十字交点且满足线索格边长约束，内置 SJ-1 与 SJ-2 两道经全空间穷举验证的唯一解关卡。

## 实测验证结果

SJ-1：SOLUTIONS=1；SJ-2：SOLUTIONS=1；verify_squarejam.py 退出码 0（SQUARE JAM VERIFIER PASS）。

## V0—V3 迭代记录

- **V0**：完成历史 1,024 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：独立运行 verify_squarejam.py 确认 SJ-1 与 SJ-2 均满足 SOLUTIONS=1，无 2×2 四边十字交点约束检验严格，前端交互落子与提示功能正常。
- **V3**：复跑 verify_squarejam.py 全部通过（SQUARE JAM VERIFIER PASS），确认前后端关卡数据 100% 一致。

## 参考资料

- [Nikoli — Square Jam (Sikaku / Square Packing Family) Rules](https://www.nikoli.co.jp/en/puzzles/)
- [Puzz.link — Square Jam Interactive Rules & Specification](https://puzz.link/rules.html?squarejam)
- [Knuth, D. E. (2000) — Dancing Links (Exact Cover & Constraint Backtracking)](https://arxiv.org/abs/cs/0011047)
