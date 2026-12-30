# Nuribou 4×4 条纹区域逻辑谜题实验室

- **项目编号**：`nuribou-stripe-region-4x4-puzzle-lab--gem40j7--p04`
- **批次 / 槽位**：`20261231-gem-40j7` / `P04`
- **类别**：`B`（益智逻辑谜题与唯一解验证实验室）
- **入口文件**：`index.html`
- **独立评审人次**：1

## 项目简介

交互式 4×4 Nuribou（涂棒）逻辑谜题实验室，强制执行 1×k/k×1 直条纹约束、等长条纹禁止对角相邻与白区单数字面积一致，NB-1/NB-2 经 2^16 全空间穷举确认唯一解。

## 迭代记录（V0—V3）

- **V0**：完成零重叠核查与 `lab/coordination` 登记。
- **V1**：完成核心实现与自动化测试/基准实验。
- **V2**：完成 1 名独立只读评审员深度审查。
- **V3**：V2 独立评审 PASS（含 MINOR 建议）：verify_nuribou.py 2^16 穷举确认 NB-1/NB-2 唯一解；V3 按建议在前端 validate() 显式增加数字提示格不可涂黑守卫，与后端验证器完全对齐。

## 权威参照

- [Janko — Nuribou Puzzle Rules & Examples](https://www.janko.at/Raetsel/Nuribou/index.htm)
- [Nikoli — Nurikabe & Polyomino Region Puzzles](https://www.nikoli.co.jp/en/puzzles/nurikabe/)
- [Grandmaster Puzzles — Shading & Region Logic Rules](https://www.gmpuzzles.com/blog/)
