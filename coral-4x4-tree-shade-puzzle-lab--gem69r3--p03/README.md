# P03 · Coral 4×4 珊瑚树涂黑连通谜题与唯一解验证实验室

- **项目 ID**：`coral-4x4-tree-shade-puzzle-lab--gem69r3--p03`
- **所属批次**：`20261231-gem-69r3`（阶段 `V3` · 状态 `已完成`）
- **分类**：B · 逻辑谜题、约束满足与唯一解交互实验室
- **入口文件**：`index.html`
- **独立评审人数**：1

## 简介

纯前端 4×4 Coral（珊瑚）逻辑谜题交互实验室，内置 CR-1（唯一解 [0,1,2,3,4,7,8,9]）与 CR-2（唯一解 [0,1,2,3,5,7,8,9]）两道经穷举验证唯一解的题库，实时校验黑格树状无环、无 2×2 块、白格触边连通及行列连续段线索。

## 迭代与独立评审记录

- **V0**：完成历史 1,088 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：穷举复核 CR-1 与 CR-2 均为严格唯一解，树无环检测、2×2 禁块与白格边界连通性逻辑正确。
- **V3**：保留经评审确认的零缺陷实现并补齐项目元数据与复验记录。

## 参考资料

- [Janko.at — Coral (Koralle) Logic Puzzle Rules & Archive](https://www.janko.at/Raetsel/Coralle/index.htm)
- [Nikoli — Pencil Puzzle Connectivity & Tree-Shading Constraints](https://www.nikoli.co.jp/en/puzzles/)
- [Knuth, D. E. (2015) — The Art of Computer Programming Vol. 4A: Combinatorial Algorithms](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
