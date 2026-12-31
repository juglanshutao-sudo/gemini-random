# Lorenz-84 大气环流混沌吸引子与强迫参数分岔实验室

- **项目 ID**：`lorenz-84-climate-chaos-lab--gem59e2--p14`
- **所属批次**：`20261231-gem-59e2`（P14）
- **分类**：E · 混沌动力系统、数值积分与数据结构引擎
- **入口文件**：`index.html`
- **阶段状态**：`V3`（已完成）

## 简介与实测结果

离线交互式三维可视化与 RK4 数值积分 E. N. Lorenz (1984) 经典低阶大气环流混沌模型（x'=-y²-z²-ax+aF, y'=xy-bxz-y+G, z'=bxy+xz-z），配套 Python Benettin Lyapunov 验证器 `verify_lorenz84.py`，实测强迫参数 F=7.8/8.0/8.5 下 λ₁ = +0.10965 / +0.23735 / +0.21324。

## 迭代记录（V0–V3）

- **V0**：完成历史 928 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：独立评审员 A 审核 PASS_WITH_FIXES：复现三组强迫参数 F=7.8/8.0/8.5 的正最大 Lyapunov 指数与轨道界，建议在 `verify_lorenz84.py` 增加 `d == 0.0` 防除零与 `math.log(0)` 保护。
- **V3**：在 `verify_lorenz84.py` 新增 `d == 0.0` 保护并复跑三组参数（λ₁=+0.10965/+0.23735/+0.21324，maxR=2.742/2.763/2.921）全部通过。

## 权威参照（≥ 3 项）

- [Lorenz, E. N. (1984) — Irregularity: A Fundamental Property of the Atmosphere, Tellus A 36(2)](https://onlinelibrary.wiley.com/doi/abs/10.1111/j.1600-0870.1984.tb00230.x)
- [Shil'nikov, A., Nicolis, G. & Nicolis, C. (1995) — Bifurcation and Predictability Analysis of a Low-Order Atmospheric Circulation Model, IJBC 5(6)](https://www.worldscientific.com/doi/abs/10.1142/S0218127495001253)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica 15](https://link.springer.com/article/10.1007/BF02128236)
