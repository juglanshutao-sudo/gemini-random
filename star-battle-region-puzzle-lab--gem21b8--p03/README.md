# Star Battle（星战）区域与行列双约束逻辑谜题实验室

- **项目 ID**：`star-battle-region-puzzle-lab--gem21b8--p03`
- **所属批次**：`20261230-gem-21b8`（槽位 `P03`）
- **分类**：B — 逻辑谜题与约束求解
- **定位与评审**：标准独立研发项目（1 名独立评审）
- **入口文件**：`index.html`

## 项目简介

交互式 5×5 单星 Star Battle 逻辑谜题实验室，内置 2 套经穷举验证唯一解的区域划分关卡，支持实时行/列/区域/八邻域冲突高亮、草稿叉号标记、提示与自动求解校验。

## 运行与验证

在浏览器打开 `index.html` 即可交互解题。

## V0–V3 迭代记录

- **V0**：完成历史 320 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-21b8。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #1 使用独立 Python 穷举求解器复验内置 2 套 5×5 谜题，确认均为严格唯一解（SOLUTIONS == 1），八邻域冲突检测与唯一解逻辑完整，Node.js 语法校验 PASS。
- **V3**：保持经双独立求解器确认唯一解的关卡与实时冲突高亮引擎，完成元数据与目录归档。

## 权威参照

- [Grandmaster Puzzles — Star Battle Rules & Techniques](https://www.gmpuzzles.com/blog/star-battle-rules-and-info/)
- [Puzzle Baron — Logic & Star Battle Constraints](https://www.logic-puzzles.org/)
- [Nikoli — Pencil Puzzle Design Principles](https://www.nikoli.co.jp/en/puzzles/)
