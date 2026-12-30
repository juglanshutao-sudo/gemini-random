# Lü（2002）桥接 Lorenz-Chen 三维混沌吸引子动力学实验室

- **项目编号**：`lu-2002-chaos-attractor-lab--gem49u1--p14`（批次 `20261231-gem-49u1` · 槽位 `P14`）
- **类别**：A · 交互可视化与数学几何 / 混沌动力学
- **入口文件**：`index.html`
- **当前状态**：已完成（V3） · 独立评审数：1

## 简介
交互式仿真吕金虎与陈关荣（2002）桥接 Lorenz 与 Chen 系统的三维混沌吸引子（dx=a(y-x), dy=-xz+cy, dz=xy-bz），配套 verify_lu_2002.py 实测 Lyapunov 指数 λ₁。

## V3 评审修复与验证记录
实跑 verify_lu_2002.py 核验 c=18/20/22 下 λ₁ 分别为 0.5606 / 1.4805 / 2.1542，JS 与 Python RK4 完全一致。

## 权威参照
- [Lü & Chen (2002) — A New Chaotic Attractor Coined, IJBC 12(3)](https://doi.org/10.1142/S0218127402004620)
- [Chen & Ueta (1999) — Yet Another Chaotic Attractor, IJBC 9(7)](https://doi.org/10.1142/S0218127499001024)
- [Lorenz (1963) — Deterministic Nonperiodic Flow, JAS 20(2)](https://doi.org/10.1175/1520-0469(1963)020<0130:DNF>2.0.CO;2)
