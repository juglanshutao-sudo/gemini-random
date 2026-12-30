# Hashiwokakero（数桥）谜题与回溯约束求解实验室

- **项目 ID**：`hashiwokakero-bridges-solver-lab--gem17d2--p03`
- **批次**：`20261230-gem-17d2`（槽位 `P03`）
- **类别**：`B` — 逻辑谜题与约束求解
- **入口文件**：`index.html`
- **独立评审数**：1 名
## 项目简介

交互式 Hashiwokakero 桥梁逻辑谜题与内置回溯约束求解器，强制双桥上限、无交叉几何约束与全图连通性校验，内置 2 道经 Python 穷举验证的唯一解关卡。

## V0–V3 迭代与独立评审闭环

- **V0**：零重叠查重（对照历史 256 项目）与 `lab/coordination` 登记。
- **V1**：完成核心功能实现、单元测试 / 数值校验与首轮实验运行。
- **V2（独立评审）**：独立评审 #1（CRITICAL）：穷举验证发现 V1 内置题 1 存在 7 个解（非唯一）、题 2 无解（中心岛度数 6 超出邻居最大容量 4）；交叉拦截时静默无提示。
- **V3（修复复验）**：使用独立 Python 穷举脚本重新构造并验证 2 道精确 SOLUTIONS == 1 的 5×5 唯一解关卡替换内置题库，并为桥交叉拦截增加状态栏提示。

## 真实权威参照

- [Nikoli — Hashiwokakero Official Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/hashiwokakero/)
- [Andersson (2009) — Hashiwokakero is NP-complete (Information Processing Letters)](https://www.sciencedirect.com/science/article/pii/S0020019009001501)
- [Simon Tatham's Portable Puzzle Collection — Bridges](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/bridges.html)
