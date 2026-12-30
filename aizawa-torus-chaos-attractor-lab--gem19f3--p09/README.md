# Aizawa 环面三维混沌吸引子 RK4 积分与发散实验室

- **项目 ID**：`aizawa-torus-chaos-attractor-lab--gem19f3--p09`
- **所属批次**：`20261230-gem-19f3`（槽位 `P09`）
- **类别**：`F` — 数值物理与动力系统
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`

## 项目简介

基于 RK4 积分的 Aizawa 环面混沌吸引子交互可视化实验室，支持参数 a/b/e 实时调节、双初值蝴蝶效应对比、3D 鼠标拖拽旋转及全参数网格有界性 Python 验证脚本。

## 使用与验证

在浏览器中打开 `index.html` 拖拽旋转观察环面混沌轨迹；运行 `python3 verify_aizawa.py` 执行 RK4 数值校验。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 288 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-19f3。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #3（MINOR）：独立四阶精度验证（dt 减半误差比 16.05）及 210 点全网格扫描均 0 发散（global max_r=2.0627）；指出 verify_aizawa.py 漏扫参数 e 且 scale=175 在 4/27 极端角点轻度裁切画布。
- **V3**：将画布缩放 scale 调优至 140 消除角点裁切，并在 verify_aizawa.py 补齐 a×b×e 三维全网格扫描；复测 PASS（max_radius=1.9254, chaos_max_div=1.6398, slider_range_bounded=true）。

## 权威参照（≥3）

- [Langford / Aizawa Torus Attractor — Dynamic Systems Reference](https://www.dynamicmath.xyz/strange-attractors/)
- [J. C. Sprott (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/eligchaos.htm)
- [Hairer, Nørsett & Wanner — Solving Ordinary Differential Equations I (RK4)](https://link.springer.com/book/10.1007/978-3-540-78862-1)
