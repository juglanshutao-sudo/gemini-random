# Battleships 4×4 舰队逻辑谜题与唯一解约束验证实验室

- **项目编号**：`battleships-4x4-fleet-puzzle-lab--gem64k7--p04`
- **所属批次**：`20261231-gem-64k7`（槽位 `P04`）
- **分类**：B · 逻辑谜题、组合推理与约束求解实验室
- **状态**：已完成（V3）
- **入口文件**：`index.html`

## 项目概述

4×4 Battleships（舰船不得八邻域相触、严格满足行列计数）交互谜题与 Python 约束求解验证器，内置 BS-1（[0,2,3,4,8,10]）与 BS-2（[0,2,3,4,8,11]）两道唯一解关卡。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 1,008 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS_WITH_FIXES：运行 verify_battleships.py 核验 BS-1 与 BS-2 均唯一满足舰队无接触与行列计数约束，建议补齐文档。
- **V3**：保持唯一解约束引擎与交互棋盘，补齐项目文档与验证记录。

## 参考资料

- [Conceptis Puzzles — Battleships Rules and Logic](https://www.conceptispuzzles.com/index.aspx?uri=puzzle/battleships/rules)
- [Sevenster, M. (2004) — Battleships as Decision Problem, ICGA Journal 27(3):142–149](https://content.iospress.com/articles/icga-journal/icg27-3-03)
- [Russell, S. & Norvig, P. — Artificial Intelligence: A Modern Approach (Constraint Satisfaction)](https://aima.cs.berkeley.edu/)
