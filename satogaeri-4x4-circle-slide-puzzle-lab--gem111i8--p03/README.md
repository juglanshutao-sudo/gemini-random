# Satogaeri 4×4 圆点滑行分区逻辑谜题与回溯唯一解验证实验室

- **项目 ID**: `satogaeri-4x4-circle-slide-puzzle-lab--gem111i8--p03`
- **所属批次**: `20270102-gem-111i8`（槽位 `P03`，类别 `B · 组合逻辑谜题与回溯验证`）
- **入口文件**: `index.html`
- **当前状态**: `已完成（V3）`｜**独立评审**: `1 名`

## 项目简介

Nikoli Satogaeri（里帰り）4×4 逻辑谜题交互实验台：每颗圆点沿直线水平或垂直滑行至目标格，路径互不交叉且每个分区恰含 1 颗终点圆点。配套 verify_satogaeri.py 回溯求解器实证 SG-1（DESTS=[12,15,1,6]）与 SG-2（DESTS=[0,5,7,14]）均满足唯一解 SOLUTIONS=1。

## 运行方式

直接在现代浏览器中打开 `index.html` 即可交互运行（零外部构建依赖）。

## V0–V3 迭代与独立评审记录

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（A）给出 MINOR_FIX：指出前端路径渲染在 paths.length === 0 空态边界下需显式保护。
- **V3**: 补充 paths.length === 0 守卫并复跑 verify_satogaeri.py，SG-1/SG-2 均返回 SOLUTIONS=1 PASS。

## 权威参照（≥ 3 条）

- [Nikoli — Satogaeri (Country Road / Homecoming) Official Rules](https://www.nikoli.co.jp/en/puzzles/satogaeri/)
- [Puzz.link — Satogaeri Interactive Puzzle Database](https://puzz.link/rules.html?satogaeri)
- [Knuth, D. E. (2020) — TAOCP Vol. 4B: Backtracking & Exact Cover Solvers](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
