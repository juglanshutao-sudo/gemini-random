# 美术馆点灯 (Light Up / Akari 4×4) 照明逻辑谜题实验室

- **项目编号**：`lightup-4x4-bulb-illumination-puzzle-lab--gem88k3--p04`
- **所属批次**：`20270101-gem-88k3` (`P04`)
- **类别**：B — 形式化逻辑谜题与求解器实验室
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目摘要

交互式 Akari (Light Up) 4×4 照明逻辑谜题与独立回溯验证器：在白格中放置灯泡使全盘被正交光线照亮、任意两灯泡互不直射且黑格数字等于其正交相邻灯泡数。内置 AK-1（唯一解 [0,3,6,9,12,15]）与 AK-2（唯一解 [1,7,9,12]），均经 verify_lightup.py 严格唯一解认证。

## 迭代记录（V0—V3）

- **V0**：完成历史 1,392 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成可运行核心实现、自动化自测脚本（及探索实验 12 种子对照基准与可视化图表）。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：独立评审通过 verify_lightup.py 确认 AK-1 与 AK-2 唯一解无歧义、灯光冲突高亮与胜负检测准确。

## 权威参考（≥3）

- [Nikoli — Akari (Light Up) Official Rules](https://www.nikoli.co.jp/en/puzzles/akari/)
- [McPhail, B. (2005) — Light Up is NP-Complete, Technical Report, Reed College](https://www.reed.edu/math/)
- [Simon Tatham's Portable Puzzle Collection — Light Up Documentation](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/lightup.html)
