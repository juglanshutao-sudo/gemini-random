# Anglers 4×4 垂钓者连鱼唯一解逻辑谜题实验室

- **项目编号**：`anglers-4x4-fish-path-puzzle-lab--gem61g4--p03`（批次 `20261231-gem-61g4` · 槽位 `P03`）
- **分类**：B · 唯一解离散逻辑谜题与动力系统实验室
- **入口文件**：`index.html`
- **独立评审数**：1
- **当前阶段**：V3（已完成）
## 项目概述

在 4×4 棋盘上实现 Anglers 逻辑谜题（每名垂钓者以恰好 L 步的不相交简单路径连接 1 条鱼并铺满全盘），内置 ANG-1 与 ANG-2 两关经 Python 精确回溯求解器证明 `SOLUTIONS=1` 的唯一解关卡，并在浏览器端执行度数与 BFS 连通性校验。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 960 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/基准验证与图表生成。
- **V2**：独立评审员 A 评定 PASS_WITH_FIXES：Python 求解器确认两关均为唯一解，但前端 `checkBoard()` 仅校验端点度为 1、中间点度为 2，理论上可能误放行“短路径 + 孤立 2×2 闭环”的不连通伪解。
- **V3**：在 `checkBoard()` 中为每名垂钓者新增从起点出发的 BFS 连通分量检查（`vis.size === cells.length`），经 Node VM 构造“直连短链 + 孤立 2×2 环”对抗用例实测已精确拦截。

## 权威参考资料

- [Nikoli / Puzzle Rules — Anglers (Fishes) Grid Path Logic Puzzle](https://www.janko.at/Raetsel/Angler/index.htm)
- [Knuth, D. E. (2015) — The Art of Computer Programming, Vol. 4, Fascicle 6: Satisfiability](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [World Puzzle Federation — GP Competition Puzzle Instruction Booklets](https://gp.worldpuzzle.org/)
