# Suguru（区块数字）唯一解八邻域逻辑谜题实验室

- **项目 ID**：`suguru-tectonic-region-puzzle-lab--gem22c9--p04`
- **所属批次**：`20261230-gem-22c9`（槽位 `P04`）
- **分类**：B — 逻辑谜题与约束求解
- **定位与评审**：标准独立研发项目（1 名独立评审）
- **入口文件**：`index.html`

## 项目简介

交互式 5×5 Suguru（Tectonic）区块数字谜题实验室，内置 2 套经穷举验证唯一解且所有区块 4-连通的关卡，支持实时同区块重复与八邻域（含对角）冲突高亮校验。

## 运行与验证

在浏览器打开 `index.html` 即可交互解题。

## V0–V3 迭代记录

- **V0**：完成历史 336 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-22c9。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #1 通过 4-连通 BFS 与独立回溯求解器复验两套 5×5 盘面，确认全部区块连通、内置解答有效且均为严格唯一解（SOLUTIONS == 1），Node.js 语法校验 PASS。
- **V3**：保持经独立验证的唯一解盘面与八邻域冲突高亮引擎，完成元数据与目录归档。

## 权威参照

- [Wikipedia — Suguru (Number Blocks Puzzle)](https://en.wikipedia.org/wiki/Suguru)
- [KrazyDad — Suguru Rules & Interactive Guide](https://krazydad.com/suguru/)
- [Grandmaster Puzzles — Region & Adjacency Logic Puzzles](https://www.gmpuzzles.com/blog/)
