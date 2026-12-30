# Nurikabe（数墙 / 岛屿与海洋）逻辑谜题与求解器

- **项目 ID**：`nurikabe-island-puzzle-studio--gem17d2--p04`
- **批次**：`20261230-gem-17d2`（槽位 `P04`）
- **类别**：`B` — 逻辑谜题与约束求解
- **入口文件**：`index.html`
- **独立评审数**：1 名
## 项目简介

交互式 Nurikabe 岛屿与连通海洋谜题，实时校验单线索岛屿面积、单一连通海洋及禁止 2×2 海池规则，内置 2 道经 Python 穷举验证的唯一解关卡与自动求解器。

## V0–V3 迭代与独立评审闭环

- **V0**：零重叠查重（对照历史 256 项目）与 `lab/coordination` 登记。
- **V1**：完成核心功能实现、单元测试 / 数值校验与首轮实验运行。
- **V2（独立评审）**：独立评审 #1（CRITICAL）：穷举验证发现 V1 内置题 1 无解、题 2 有 7 个解（非唯一）；初始全白状态即直接显示告警文案。
- **V3（修复复验）**：通过 Python 穷举筛选替换为 2 道精确 SOLUTIONS == 1 的 5×5 唯一解谜题，并将初始空盘改为中性引导文案。

## 真实权威参照

- [Nikoli — Nurikabe Official Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/nurikabe/)
- [Holzer, Klein & Kutrib (2004) — On the NP-Completeness of the NURIKABE Pencil Puzzle](https://link.springer.com/chapter/10.1007/978-3-540-27810-8_19)
- [Brandon McPhail — The Complexity of Puzzles (Nurikabe)](https://www.reed.edu/math/theses/2003/McPhail.pdf)
