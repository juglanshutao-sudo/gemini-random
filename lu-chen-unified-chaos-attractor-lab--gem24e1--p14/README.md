# Lü (2002) 桥接混沌吸引子相空间实验室

- **项目 ID**：`lu-chen-unified-chaos-attractor-lab--gem24e1--p14`
- **批次**：`20261230-gem-24e1`（槽位 `P14`）
- **类别**：F · 动力学与混沌数值物理实验室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3） · 独立评审数：1

## 项目概述

交互式 RK4（dt=0.002）可视化 Lü (2002) 临界桥接混沌吸引子（dx=a(y-x), dy=-xz+cy, dz=xy-bz），支持 a/b/c 参数调节、多平面投影与 Benettin 双轨 λ₁ 估算，并附长时程 Python 校验脚本 verify_lu_attractor.py（c=20 时 λ₁≈1.355）。

## V0—V3 迭代摘要

- **V0**：完成与历史 368 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成实现与自动化自测/实验验证。
- **V2**：接受 1 名独立只读评审审计。
- **V3**：将 verify_lu_attractor.py 积分步数延长至 N=40000（T=80）提升 λ₁ 收敛精度并加除零保护；移除前端原始 LaTeX、展示完整非零不动点坐标 (±√(bc), ±√(bc), c) 并优化空闲帧重绘。

## 权威参考资料

- [J. Lü & G. Chen (2002) — A New Chaotic Attractor Coined (IJBC 12(3), 659-661)](https://www.worldscientific.com/doi/abs/10.1142/S0218127402004620)
- [J. Lü, G. Chen & S. Zhang (2002) — Dynamical Analysis of a New Chaotic Attractor (IJBC)](https://www.worldscientific.com/doi/abs/10.1142/S0218127402004851)
- [S. H. Strogatz — Nonlinear Dynamics and Chaos](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
