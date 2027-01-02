# Belousov-Zhabotinsky (Willamowski-Rössler) 3D 化学混沌吸引子交互实验室

- **项目编号**：`belousov-zhabotinsky-3d-chaos-lab--gem112j9--p14`
- **所属批次**：`20270102-gem-112j9`（槽位 `P14`）
- **分类**：`A` — 数学曲线与解析几何交互可视化
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：`1`

## 项目简介

纯前端 RK4 质量作用化学动力学交互实验室，复现 Willamowski-Rössler (1980) 三维非负浓度化学混沌模型，实时绘制 X–Y 与 X–Z 浓度相图、监测最小浓度正定性并计算最大李雅普诺夫指数 λ₁（k₅=16.5 混沌态 λ₁=+0.62353，k₅=16.2 混沌起始态 λ₁=+0.02883，k₅=16.8 危机后不动点 λ₁=-3.47129）。

## 迭代记录（V0–V3）

- **V0**：完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**：1 名独立评审（A）给出 PASS_WITH_FIXES：Python 验证器三组预设全部精确复现；指出前端步数（4000/12000）短于验证器（5000/20000），导致 k₅=16.2 预设前端误报为 Limit Cycle（λ₁=-0.0487），且缺少发散保护。
- **V3**：将前端步数与验证器完全对齐（warmup=5000, steps=20000）并补充 Number.isFinite/r>1e5 发散保护；Node VM 复验 k₅=16.2 得 λ₁=+0.02883（Chaotic Attractor）、k₅=16.5 得 λ₁=+0.62353，与 Python 完全一致。

## 权威参照（≥3）

- [Willamowski, K.-D. & Rössler, O. E. (1980) — Irregular Oscillations in a Realistic Abstract Quadratic Mass Action System (Z. Naturforsch. A)](https://doi.org/10.1515/zna-1980-0308)
- [Aguda, B. D. & Clarke, B. L. (1988) — Dynamic Elements of Mixed-Mode Oscillations and Chaos in the Belousov-Zhabotinsky Reaction](https://doi.org/10.1063/1.455275)
- [Epstein, I. R. & Pojman, J. A. (1998) — An Introduction to Nonlinear Chemical Dynamics (Oxford University Press)](https://global.oup.com/academic/product/an-introduction-to-nonlinear-chemical-dynamics-9780195096705)
