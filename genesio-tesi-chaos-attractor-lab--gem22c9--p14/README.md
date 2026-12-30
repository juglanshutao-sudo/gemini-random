# Genesio-Tesi 三阶非线性混沌吸引子 RK4 实验室

- **项目 ID**：`genesio-tesi-chaos-attractor-lab--gem22c9--p14`
- **所属批次**：`20261230-gem-22c9`（槽位 `P14`）
- **分类**：F — 混沌动力系统与科学计算
- **定位与评审**：标准独立研发项目（1 名独立评审）
- **入口文件**：`index.html`

## 项目简介

Genesio-Tesi（1992）三阶单二次项混沌系统（dx/dt=y, dy/dt=z, dz/dt=-cx-by-az+x²，经典 a=0.44, b=1.10, c=1.00）交互式三维 RK4 相空间实验室，内置全界有界滑块窗口与双轨微扰分离监测。

## 运行与验证

在浏览器打开 `index.html` 交互探索，或运行 `python3 verify_genesio_tesi.py` 复验数值轨线。

## V0–V3 迭代记录

- **V0**：完成历史 336 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-22c9。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #3 扫描全部 160 组 (a, b) 滑块网格，确认经典点 (0.44, 1.10) 通过（max_radius=1.3869, chaos_max_div=1.2512），但发现 15/160 极端低阻尼组合（a≤0.44, b≤1.07）发生轨线发散（MAJOR），且暂态循环与 s2 分离计算缺少有界保护（MINOR）。
- **V3**：收紧滑块至经验证 100% 有界的混沌窗口 a∈[0.44, 0.50], b∈[1.08, 1.20]，并在暂态循环与 maxDiv 计算加入有限性及半径防溢出保护，Node.js 语法与 RK4 数值校验全量 PASS。

## 权威参照

- [R. Genesio & A. Tesi (1992) — Harmonic balance methods for the analysis of chaotic dynamics in nonlinear systems (Automatica 28)](https://www.sciencedirect.com/science/article/pii/000510989290177H)
- [J. C. Sprott — Chaos and Time-Series Analysis](https://sprott.physics.wisc.edu/chaostsa/)
- [Wikipedia — List of Chaotic Maps & Flows](https://en.wikipedia.org/wiki/List_of_chaotic_maps)
