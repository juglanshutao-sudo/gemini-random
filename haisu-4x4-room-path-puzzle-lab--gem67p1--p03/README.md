# Haisu 4×4 房间重访计数哈密顿路径谜题与唯一解验证实验室

- **项目编号**：`haisu-4x4-room-path-puzzle-lab--gem67p1--p03`（20261231-gem-67p1 / P03）
- **分类**：B · 经典逻辑谜题、约束满足与唯一解验证实验室
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目简介

纯前端 4×4 Haisu 逻辑谜题交互平台及配套 Python 穷举验证器 verify_haisu.py：玩家需从 S 到 G 遍历全部 16 格且在第 k 次进入某房间时经过标有数字 k 的格子，内置 HS-1 与 HS-2 两道经回溯穷举严格证明唯一解（SOLUTIONS=1）的关卡。

## 实测验证指标

- `HS-1` 唯一解验证：`SOLUTIONS=1`（`[0,1,5,4,8,12,13,9,10,6,2,3,7,11,15,14]`）
- `HS-2` 唯一解验证：`SOLUTIONS=1`（`[12,8,4,0,1,5,6,10,9,13,14,15,11,7,3,2]`）

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,056 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：独立运行 verify_haisu.py 确认 HS-1 与 HS-2 均严格满足 SOLUTIONS=1，前后端房间划分、起点终点与提示数字 100% 一致。
- **V3**：保持核心实现零缺陷并通过终轮回归检查。

## 权威参考资料

- [Nikoli — Puzzle Rules & Logic Path Puzzles](https://www.nikoli.co.jp/en/puzzles/)
- [Puzz.link — Haisu Interactive Puzzle Rules & Editor](https://puzz.link/rules.html?haisu)
- [Knuth, D. E. (2011) — The Art of Computer Programming, Vol. 4A: Combinatorial Algorithms](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
