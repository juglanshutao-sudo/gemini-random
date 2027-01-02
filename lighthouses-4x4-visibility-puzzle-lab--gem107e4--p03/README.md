# Lighthouses 4×4 灯塔视距与不相邻船只逻辑谜题实验室

- **项目 ID**：`lighthouses-4x4-visibility-puzzle-lab--gem107e4--p03`
- **批次 / 槽位**：`20270102-gem-107e4` / `P03`
- **类别**：`B`（组合谜题与交互求解）
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

4×4 网格灯塔视距（同行同列计数）与八邻域不相邻船只逻辑谜题交互实验室，经 `verify_lighthouses.py` 穷举核验内置两道预设题（LH-1/LH-2）均存在严格唯一解。

## 迭代记录（V0–V3）

- **V0**：完成全历史 1,696 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并通过初始单元测试/实验运行。
- **V2**：完成 1 名独立只读子智能体深度评审。
- **V3**：应用 Reviewer-A 修复：修正 `btnHint` 优先移除用户误放船只再补全缺失船只，状态栏并行展示全部同时触发的约束冲突；Python 穷举与 Node VM 复验 2/2 唯一解通过。

## 权威参照（References）

- [Nikoli / Puzzle Wiki: Lighthouses (Battleships variant)](https://www.janko.at/Raetsel/Leuchttuerme/index.htm)
- [Simon Tatham's Portable Puzzle Collection](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/)
- [Wikipedia: Battleship (puzzle)](https://en.wikipedia.org/wiki/Battleship_(puzzle))
