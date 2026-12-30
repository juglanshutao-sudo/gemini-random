# Shikaku (四角に切れ) 矩形划分谜题与约束求解实验室

- **项目 ID**：`shikaku-rectangle-partition-lab--gem18e5--p04`
- **所属批次**：`20261230-gem-18e5`（槽位 `P04`）
- **类别**：`B` — 逻辑谜题与约束求解
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`

## 项目简介

内置 2 道经独立穷举验证严格唯一解（SOLUTIONS == 1）的 6×6 Shikaku 矩形划分谜题，支持鼠标拖拽框选矩形、面积/线索唯一性即时校验与回溯求解。

## 使用与验证

在浏览器中打开 `index.html`，按住鼠标在棋盘上拖出恰好包含单个数字且面积相等的矩形，直至覆盖全盘。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 272 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-18e5。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #1（PASS）：独立 Python 精确覆盖回溯验证 2 道 6×6 关卡均精确满足 SOLUTIONS == 1，拖拽矩形防重叠与线索校验逻辑正确。
- **V3**：保留经穷举验证的唯一解关卡与前端交互实现，完成语法与目录合规复验。

## 权威参照（≥3）

- [Nikoli Official Rules — Shikaku](https://www.nikoli.co.jp/en/puzzles/shikaku/)
- [Takenaga et al. (2013) — NP-Completeness of Shikaku](https://link.springer.com/chapter/10.1007/978-3-642-38236-9_34)
- [Simon Tatham's Portable Puzzle Collection — Rectangles](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/rect.html)
