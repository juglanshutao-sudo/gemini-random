# Dominosa（多米诺骨牌重构）唯一解逻辑谜题实验室

- **项目 ID**：`dominosa-domino-tiling-puzzle-lab--gem21b8--p04`
- **所属批次**：`20261230-gem-21b8`（槽位 `P04`）
- **分类**：B — 逻辑谜题与约束求解
- **定位与评审**：标准独立研发项目（1 名独立评审）
- **入口文件**：`index.html`

## 项目简介

交互式 4×5（0–3 骨牌全集 10 张）Dominosa 逻辑谜题实验室，内置 2 套唯一解盘面，支持点击格边成对连接/断开骨牌、重复骨牌冲突高亮、剩余骨牌清单追踪与实时胜利校验。

## 运行与验证

在浏览器打开 `index.html` 即可交互解题。

## V0–V3 迭代记录

- **V0**：完成历史 320 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-21b8。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #1 使用独立 Python 回溯求解器穷举 2 套 4×5 盘面，确认均仅存在 1 组满足 10 张全集骨牌不重复的精确铺砌（SOLUTIONS == 1），Node.js 语法校验 PASS。
- **V3**：保持经独立求解器确认唯一解的盘面数据与骨牌清单同步状态机，完成元数据与目录归档。

## 权威参照

- [Simon Tatham's Portable Puzzle Collection — Dominosa](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/dominosa.html)
- [Wikipedia — Dominosa (O.S. Adler, 1874)](https://en.wikipedia.org/wiki/Dominosa)
- [Grandmaster Puzzles — Domino Division Rules](https://www.gmpuzzles.com/blog/)
