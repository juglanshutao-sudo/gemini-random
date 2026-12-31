# Akichi 4×4 最大连通白区逻辑谜题实验室

- **项目编号**：`akichi-4x4-max-open-area-puzzle-lab--gem62h5--p04`（批次 `20261231-gem-62h5` · 槽位 `P04`）
- **分类**：B · 逻辑谜题与唯一解约束求解实验室
- **入口文件**：`index.html`
- **探索研发**：否 ｜ **真实需求证据**：否 ｜ **独立评审数**：1

## 项目摘要

交互式 4×4 Akichi 逻辑谜题（黑格不相邻、全局白格连通、每区域内最大白连通分量面积等于数字线索）与穷举校验脚本 verify_akichi.py。两道关卡均经 2^16 状态空间验证存在唯一解：AK-1 (SOLUTIONS=1, BLACK=[0, 2, 9, 11, 12]) 与 AK-2 (SOLUTIONS=1, BLACK=[0, 3, 6, 8, 14])。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 976 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：核验 verify_akichi.py 两道关卡均严格唯一解，前端白格连通性与分区域最大连通块计算逻辑无误。
- **V3**：完成元数据标准化与合规校验。

## 权威参照

- [Nikoli — Akichi Official Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/akichi/)
- [Puzz.link — Akichi Rules & Interactive Reference](https://puzz.link/rules.html?akichi)
- [Cormen et al. (2022) — Introduction to Algorithms (4th ed.), BFS Connected Components](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
