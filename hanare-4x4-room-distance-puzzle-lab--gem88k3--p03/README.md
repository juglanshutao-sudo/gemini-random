# 离室距阵 (Hanare 4×4) 房间单圆距离逻辑谜题实验室

- **项目编号**：`hanare-4x4-room-distance-puzzle-lab--gem88k3--p03`
- **所属批次**：`20270101-gem-88k3` (`P03`)
- **类别**：B — 形式化逻辑谜题与求解器实验室
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目摘要

交互式 Hanare 4×4 逻辑谜题与独立回溯求解验证器：每个房间恰好放置一枚带格数标记的圆，且同行/同列相邻两圆的间隔格数必须等于两者房间面积之差的绝对值。内置 HN-1（唯一解 [1,3,6,8,14]）与 HN-2（唯一解 [2,4,6,11,12]）两道经 verify_hanare.py 穷举验证的唯一解关卡。

## 迭代记录（V0—V3）

- **V0**：完成历史 1,392 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成可运行核心实现、自动化自测脚本（及探索实验 12 种子对照基准与可视化图表）。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：独立评审通过 verify_hanare.py 复核 HN-1 与 HN-2 均为严格唯一解且前端规则判定与求解器一致，无缺陷。

## 权威参考（≥3）

- [Nikoli — Hanare (はなれ) Official Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/)
- [Puzz.link — Hanare Interactive Rules & Editor Reference](https://puzz.link/rules.html?hanare)
- [Knuth, D. E. (2022) — The Art of Computer Programming, Vol. 4B: Combinatorial Algorithms (Backtracking)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
