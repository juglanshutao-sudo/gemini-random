# Kaplan-Yorke 耗散混沌映射与分形维数 ($D_{KY}$) 动力系统实验室

- **项目编号**：`kaplan-yorke-map-chaos-lab--gem90m5--p09`（批次 `20270101-gem-90m5` · 槽位 `P09`）
- **分类**：E · 非线性动力系统与混沌
- **配额标签**：常规工程/研究项目
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审 1 次）

## 简介

交互式研究二维耗散映射 x_{n+1}=2x_n mod 1, y_{n+1}=α y_n + cos(4π x_n)，精确展示解析 Lyapunov 指数 λ₁=ln 2, λ₂=ln α 与 Kaplan-Yorke 维数 D_KY = 1 - λ₁/λ₂，配套 Python 验证脚本 verify_kaplan_yorke.py。

## 迭代与独立评审修复（V0 → V3）

- **V0**：去重立项、收集 ≥3 个真实权威参照并确定验证指标。
- **V1**：实现完整程序/实验脚本并运行初始测试与基准采集。
- **V2**：完成 1 份独立评审核查。
- **V3**：独立评审直接 PASS；verify_kaplan_yorke.py 复验 α=0.20/0.35/0.50 对应 D_KY=1.43068/1.66025/2.00000 与解析值零偏差。

## 权威参照

- [J. L. Kaplan & J. A. Yorke, Chaotic Behavior of Multidimensional Difference Equations (1979)](https://link.springer.com/chapter/10.1007/BFb0064319)
- [Scholarpedia — Kaplan-Yorke Conjecture & Dimension](http://www.scholarpedia.org/article/Attractor_dimensions)
- [E. Ott, Chaos in Dynamical Systems (2nd ed., Cambridge, 2002)](https://www.cambridge.org/core/books/chaos-in-dynamical-systems/)
