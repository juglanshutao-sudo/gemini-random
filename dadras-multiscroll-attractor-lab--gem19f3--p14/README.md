# Dadras 多涡卷三维混沌吸引子 RK4 交互实验室

- **项目 ID**：`dadras-multiscroll-attractor-lab--gem19f3--p14`
- **所属批次**：`20261230-gem-19f3`（槽位 `P14`）
- **类别**：`F` — 数值物理与动力系统
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`

## 项目简介

基于 RK4 积分的 Dadras-Momeni (2009) 多涡卷三维混沌吸引子交互实验室，支持参数 a/b/c 调节、双初值蝴蝶效应对比、3D 鼠标旋转及配套 Python 全网格数值核验脚本。

## 使用与验证

在浏览器中打开 `index.html` 调节参数观察多涡卷混沌吸引子；运行 `python3 verify_dadras.py` 执行数值校验。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 288 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-19f3。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #3（MINOR）：四阶 RK4 精度与 125 点全参数网格扫描 0 发散、0 不动点坍缩（global max_r=30.05）；指出 verify_dadras.py 漏扫参数 b 且 scale=22 在 10/27 极端角点超出画布。
- **V3**：将画布缩放 scale 调整为 15 消除角点裁切，并在 verify_dadras.py 补齐 a×b×c 三维全网格扫描；复测 PASS（max_radius=15.4245, chaos_max_div=17.2355, slider_range_bounded=true）。

## 权威参照（≥3）

- [Dadras & Momeni (2009) — A Novel Three-Dimensional Autonomous Chaotic System Generating Two, Three and Four-Scroll Attractors (Physics Letters A)](https://www.sciencedirect.com/science/article/abs/pii/S0375960109009591)
- [J. C. Sprott — Chaos and Time-Series Analysis (Oxford University Press)](https://sprott.physics.wisc.edu/chaostsa/)
- [Hairer, Nørsett & Wanner — Solving Ordinary Differential Equations I (RK4)](https://link.springer.com/book/10.1007/978-3-540-78862-1)
