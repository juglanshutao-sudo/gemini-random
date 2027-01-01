# Hartley Oscillator 混沌振荡电路三维相空间与 Lyapunov 实验室

- **项目 ID**：`hartley-oscillator-chaos-lab--gem99w5--p09`
- **批次 / 槽位**：`20270102-gem-99w5` / `P09`
- **类别**：A（数学几何与动力学可视化）
- **入口文件**：`index.html`
- **配额属性**：探索研发=否 · 真实需求证据=否 · 独立评审=1 人次
- **当前状态**：`已完成 (V3)`

## 简介

交互式 Hartley 混沌振荡器三维相空间投影与时间序列实验室，内置 RK4 数值积分与独立 Benettin 最大 Lyapunov 指数验证器（a=0.42: λ₁=+0.16288, maxR=4.421）。

## V3 评审修复与验证记录

独立评审 Reviewer-A 判定 PASS；`verify_hartley.py` 复验三组混沌参数（a=0.40/0.42/0.45）均给出正最大 Lyapunov 指数（+0.13879 至 +0.17906）且轨线有界。

## 真实权威参照

- [Tchitnga et al. (2012): Hartley's oscillator — The simplest chaotic two-component circuit (Chaos, Solitons & Fractals)](https://doi.org/10.1016/j.chaos.2012.01.003)
- [Benettin et al. (1980): Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://doi.org/10.1007/BF02128236)
- [Sprott (2010): Elegant Chaos — Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/chaostsa/)
