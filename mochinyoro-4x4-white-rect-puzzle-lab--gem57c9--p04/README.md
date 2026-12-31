# Mochinyoro 4×4 白色矩形块逻辑谜题与唯一解验证实验室

- **项目编号**：`mochinyoro-4x4-white-rect-puzzle-lab--gem57c9--p04`（批次 `20261231-gem-57c9` · 槽位 `P04`）
- **分类**：B · 零依赖纯前端逻辑谜题与穷举唯一解实验室
- **阶段与状态**：`V3` · 已完成
- **独立评审**：1 名独立只读子智能体评审完成

## 简介

纯前端 4×4 Mochinyoro 逻辑谜题实验室，校验白格连通块必须为严格矩形、黑格不得形成 2×2 块、数字白块面积匹配且所有白矩形块在斜对角上彼此连通，内置 2¹⁶ 穷举器验证两套关卡（Mochi-Quad-Rect、Mochi-Penta-Stream）均为唯一解。

## 核心说明与复现

- 规则要点：每个正交白格连通块必须是完整矩形；任意 2×2 区域不可全黑；每个提示数字格所在白矩形面积等于数字；所有白矩形块通过顶点斜对角连通成单一整体。
- 唯一解验证：`2^16` 穷举实测 `Mochi-Quad-Rect`（`sols=1`）与 `Mochi-Penta-Stream`（`sols=1`）。

## 迭代记录（V0 → V3）

- **V0**：完成历史 896 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：完成 1 名独立只读评审员审阅。
- **V3**：采纳独立评审员 A 建议：将界面文案“回溯求解”修正为准确的“穷举求解”，并将唯一解/多解后缀改为按 `sols.length === 1` 动态判定，完成 JS 语法复验。

## 参考资料

- [Puzz.link — Mochinyoro Puzzle Rules](https://puzz.link/rules.html?mochinyoro)
- [Nikoli — Mochikoro / Nurikabe Family Overview](https://www.nikoli.co.jp/en/puzzles/nurikabe/)
- [Kudahl, C. (2016) — On the Complexity of Nurikabe and Related Grid Puzzles](https://arxiv.org/abs/1605.05288)
