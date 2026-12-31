# Lorenz-Stenflo (1996) 四维超混沌声重力波系统可视化与李雅普诺夫实验室

- **项目编号**：`lorenz-stenflo-1996-chaos-lab--gem67p1--p09`（20261231-gem-67p1 / P09）
- **分类**：A · 经典数学曲线、微分几何与空间动力学可视化
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目简介

纯前端 4D Lorenz-Stenflo（1996）声重力波混沌系统 RK4 实时轨道投影工作室及配套 Python Benettin 李雅普诺夫指数验证器 verify_lorenz_stenflo.py，在经典参数 a=1.0, b=0.7, d=1.5 下支持 c∈[20,32] 实时探索与 3D 投影切换。

## 实测验证指标

- `c=24.0`: `λ₁ = +0.16999`, `maxR = 35.812`
- `c=26.0`: `λ₁ = +0.15151`, `maxR = 38.785`
- `c=30.0`: `λ₁ = +0.20572`, `maxR = 44.602`

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,056 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：独立运行 verify_lorenz_stenflo.py 复现 c=24/26/30 的正最大李雅普诺夫指数与 maxR 基准，与前端预置表 100% 一致。
- **V3**：保持核心实现零缺陷并通过终轮回归检查。

## 权威参考资料

- [Stenflo, L. (1996) — Generalized Lorenz Equations for Acoustic-Gravity Waves in the Atmosphere, Physica Scripta 53(1), 83–84](https://doi.org/10.1088/0031-8949/53/1/015)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica 15, 9–20](https://doi.org/10.1007/BF02128236)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows, World Scientific](https://sprott.physics.wisc.edu/chaostsa/)
