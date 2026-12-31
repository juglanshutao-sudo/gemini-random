# Liu (2004) 二次非线性混沌吸引子与 Lyapunov 指数实验室

- **项目编号**：`liu-2004-quadratic-chaos-lab--gem62h5--p09`（批次 `20261231-gem-62h5` · 槽位 `P09`）
- **分类**：A · 数学曲线、混沌动力学与交互几何工作室
- **入口文件**：`index.html`
- **探索研发**：否 ｜ **真实需求证据**：否 ｜ **独立评审数**：1

## 项目摘要

交互式 3D 探索 Liu et al. (2004) 二次混沌系统 dx/dt=a(y−x), dy/dt=bx−kxz, dz/dt=−cz+hx² 的双涡卷吸引子与分岔演化，配套独立 Python RK4+Benettin 正交化校验脚本 verify_liu.py。实测三组参数最大 Lyapunov 指数：b=36.0 时 λ₁=+1.61505 (maxR=86.895)、b=40.0 时 λ₁=+1.61694 (maxR=87.985)、b=44.0 时 λ₁=+1.84336 (maxR=108.264)。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 976 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：独立运行 verify_liu.py 复核全部三组参数下的最大 Lyapunov 指数与轨道有界半径，确认前端 RK4 积分步长与 3D 投影逻辑正确。
- **V3**：完成元数据与文档整理并通过全仓合规校验。

## 权威参照

- [Liu, C., Liu, T., Liu, L., & Liu, K. (2004) — A new chaotic attractor, Chaos, Solitons & Fractals 22(5):1031–1038](https://www.sciencedirect.com/science/article/abs/pii/S0960077904001481)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for smooth dynamical systems, Meccanica 15:9–20](https://link.springer.com/article/10.1007/BF02128236)
- [Strogatz, S. H. (2015) — Nonlinear Dynamics and Chaos (2nd ed.), Westview Press](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
