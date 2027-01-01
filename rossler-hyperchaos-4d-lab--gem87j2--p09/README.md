# P09 — 四维 Rössler 超混沌系统 (4D Hyperchaos) 交互相空间实验室

- **项目 ID**: `rossler-hyperchaos-4d-lab--gem87j2--p09`
- **批次**: `20270101-gem-87j2` | **分类**: `A` (交互几何与动力系统可视化实验室) | **状态**: `已完成 (V3)`
- **入口文件**: `index.html` | **独立评审**: `1 名`

## 概述

纯本地 HTML5 Canvas 四维 Rössler 超混沌吸引子（dx=-y-z, dy=x+ay+w, dz=b+xz, dw=-cz+dw）三维投影与双正李雅普诺夫指数实验室，配套 Python RK4 + Benettin QR 正交化验证脚本（verify_rossler_4d.py），实测 d=0.050 下 λ=[+0.1386, +0.0245, +0.0051, -22.4901]。

## 验证与 V3 迭代记录

- **实测验证**: verify_rossler_4d.py (dt=0.002) 实测 d=0.045: λ=[+0.0596, +0.0548, +0.0211, -13.5868]；d=0.050: λ=[+0.1386, +0.0245, +0.0051, -22.4901]；d=0.055: λ=[+0.1558, +0.0347, +0.0132, -49.0394]。
- **V3 修复与复验**: 根据独立评审修复：将 verify_rossler_4d.py 的 RK4 步长由 dt=0.005 缩小至 dt=0.002（warmup=15000, steps=60000）以提升陡峭尖峰积分精度并按降序排列李雅普诺夫谱；同时将前端预热步数提升至 5000。

## 参考来源

- [Rössler, O. E. (1979) — An Equation for Hyperchaos, Physics Letters A 71(2-3): 155-157](https://doi.org/10.1016/0375-9601(79)90150-6)
- [Benettin, G., Galgani, L., Giorgilli, A. & Strelcyn, J.-M. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica 15](https://doi.org/10.1007/BF02128236)
- [Strogatz, S. H. (2015) — Nonlinear Dynamics and Chaos (2nd ed.), Westview Press](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos)
