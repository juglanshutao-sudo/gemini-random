# Akari (Light Up) 逻辑照明谜题与精确求解实验室

- **项目 ID**：`akari-light-up-puzzle-solver--gem18e5--p03`
- **所属批次**：`20261230-gem-18e5`（槽位 `P03`）
- **类别**：`B` — 逻辑谜题与约束求解
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`

## 项目简介

内置 2 道经独立穷举验证严格唯一解（SOLUTIONS == 1）的 7×7 Akari 照明谜题，支持实时光照传播、灯泡冲突高亮、数字壁约束检查与内置回溯求解器。

## 使用与验证

在浏览器中打开 `index.html`，左键放置/移除灯泡、右键标记禁止格，可点击提示或一键求解验证。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 272 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-18e5。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #1（PASS）：通过独立 Python 精确回溯程序穷举验证，内置 2 道 7×7 关卡均满足 SOLUTIONS == 1，且照明射线、冲突检测与胜利判据无误。
- **V3**：保留经穷举验证的唯一解关卡与前端求解逻辑，完成语法与目录合规复验。

## 权威参照（≥3）

- [Nikoli Official Rules — Akari (Light Up)](https://www.nikoli.co.jp/en/puzzles/akari/)
- [McPhail (2005) — Light Up is NP-Complete](https://www.win.tue.nl/~gwoegi/papers/lightup.pdf)
- [Simon Tatham's Portable Puzzle Collection — Light Up](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/lightup.html)
