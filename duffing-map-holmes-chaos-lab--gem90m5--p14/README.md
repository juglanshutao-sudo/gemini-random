# Holmes 离散 Duffing 混沌映射与奇异吸引子动力系统实验室

- **项目编号**：`duffing-map-holmes-chaos-lab--gem90m5--p14`（批次 `20270101-gem-90m5` · 槽位 `P14`）
- **分类**：E · 非线性动力系统与混沌
- **配额标签**：常规工程/研究项目
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审 1 次）

## 简介

交互式探索 Holmes 离散 Duffing 映射 x_{n+1}=y_n, y_{n+1}=-b x_n + a y_n - y_n³（经典参数 a=2.75, b=0.20），内置 QR 分解 Lyapunov 指数谱、分岔图与配套 Python 验证器 verify_duffing_map.py。

## 迭代与独立评审修复（V0 → V3）

- **V0**：去重立项、收集 ≥3 个真实权威参照并确定验证指标。
- **V1**：实现完整程序/实验脚本并运行初始测试与基准采集。
- **V2**：完成 1 份独立评审核查。
- **V3**：独立评审直接 PASS；verify_duffing_map.py 复验 a=2.68/2.72/2.75 最大 Lyapunov 指数 λ₁=+0.19311/+0.36287/+0.47574 与耗散和 λ₁+λ₂=ln(b) 精确一致。

## 权威参照

- [P. Holmes, A Nonlinear Oscillator with a Strange Attractor (Phil. Trans. R. Soc. A, 1979)](https://royalsocietypublishing.org/doi/10.1098/rsta.1979.0068)
- [MathWorld — Duffing Map](https://mathworld.wolfram.com/DuffingMap.html)
- [S. H. Strogatz, Nonlinear Dynamics and Chaos (2nd ed., Westview, 2015)](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
