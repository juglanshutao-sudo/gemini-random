# Tents & Trees（帐篷与树）逻辑谜题与双射约束验证实验室

- **项目编号**：`tents-and-trees-puzzle-solver--gem20a7--p03`（Batch `20261230-gem-20a7` / `P03`）
- **类别**：`B` — 逻辑谜题与组合求解
- **入口文件**：`index.html`
- **当前状态**：`已完成`（`V3`）

## 简介

经典 Tents & Trees（露营帐篷）6×6 逻辑谜题交互平台，内置树-帐篷正交 1 对 1 双射（增广路二分匹配）、8 邻域帐篷禁邻冲突检测与行列计数校验，全部关卡经穷举回溯验证严格唯一解。

## 迭代记录（V0–V3）

- **V0**：完成历史 304 项目程序化零重叠查重并在 `lab/coordination` 登记立项。
- **V1**：完成核心功能实现、单元测试 / 数值验证脚本与首轮基准图表生成。
- **V2**：独立评审 #1 独立编写 Python 回溯求解器对内置 2 套 6×6 谜题进行穷举校验：Puzzle 0 与 Puzzle 1 均严格满足 SOLUTIONS == 1（各 7 顶帐篷），且前端双射校验与 8 邻域禁邻检测无误。
- **V3**：保留经独立穷举认证的唯一解谜题集与实时冲突高亮，完成归档。

## 参考资料

- [Simon Tatham's Portable Puzzle Collection — Tents](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/tents.html)
- [Nikoli / Logic Puzzles — Tents Rules & Complexity](https://en.wikipedia.org/wiki/Tents_and_Trees)
- [Kuhn / Berge Augmenting Path Bipartite Matching](https://cp-algorithms.com/graph/kuhn_maximum_bipartite_matching.html)
