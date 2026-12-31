# Paint Area 4×4 区域涂色逻辑谜题与唯一解约束验证实验室

- **项目编号**：`paint-area-4x4-region-puzzle-lab--gem65m8--p04`
- **所属批次**：`20261231-gem-65m8`（槽位 `P04`）
- **类别**：B · 逻辑谜题、组合博弈与唯一解约束验证实验室
- **入口文件**：`index.html`
- **独立评审数**：1

## 项目简介

Paint Area 4×4 区域涂色逻辑谜题交互平台及 Python 全空间求解验证器（verify_paintarea.py），每个粗线区域必须整块涂黑或留白、满足数字线索邻接黑格数且禁止 2×2 全黑或全白块，内置 PA-1 与 PA-2 两道唯一解关卡。

## 实测验证结果

PA-1（BLACK_REGIONS=[0,2,4]）：SOLUTIONS=1；PA-2（BLACK_REGIONS=[1,3,5]）：SOLUTIONS=1；verify_paintarea.py 退出码 0。

## V0—V3 迭代记录

- **V0**：完成历史 1,024 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：核验 verify_paintarea.py 全空间枚举确认 PA-1（BLACK_REGIONS=[0,2,4]）与 PA-2（BLACK_REGIONS=[1,3,5]）均为唯一解（SOLUTIONS=1），2×2 同色禁则与数字线索判定无误。
- **V3**：复跑 verify_paintarea.py 通过（PAINTAREA VERIFIER PASS），确认前后端区域划分与答案严格同步。

## 参考资料

- [Puzz.link — Paint Area (Paintarea) Official Rules](https://puzz.link/rules.html?paintarea)
- [Nikoli — Nurikabe & Region Shading Puzzle Design Principles](https://www.nikoli.co.jp/en/puzzles/nurikabe/)
- [Rossi, F., van Beek, P. & Walsh, T. (2006) — Handbook of Constraint Programming, Elsevier](https://www.sciencedirect.com/book/9780444527264/handbook-of-constraint-programming)
