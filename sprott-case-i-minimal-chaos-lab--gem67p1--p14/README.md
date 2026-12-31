# Sprott Case I 极简三维混沌流可视化与李雅普诺夫指数实验室

- **项目编号**：`sprott-case-i-minimal-chaos-lab--gem67p1--p14`（20261231-gem-67p1 / P14）
- **分类**：A · 经典数学曲线、微分几何与空间动力学可视化
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目简介

纯前端 Sprott Case I（1994）极简三维二次非线性混沌系统（dx=-ay, dy=x+z, dz=x+y²-z）RK4 相空间投影交互实验室及配套 Python Benettin 李雅普诺夫指数验证器 verify_sprott_i.py，覆盖经典混沌区间 a∈[0.18, 0.23]。

## 实测验证指标

- `a=0.190`: `λ₁ = +0.00640`, `maxR = 1.070`
- `a=0.200`: `λ₁ = +0.02259`, `maxR = 1.136`
- `a=0.220`: `λ₁ = +0.03849`, `maxR = 1.266`

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,056 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS_WITH_MINOR：独立运行 verify_sprott_i.py 复现 a=0.19/0.20/0.22 的正 λ₁ 基准；指出滑块步长 0.005 而 LYAP_REF 仅按 toFixed(2) 索引，导致 a=0.195 误匹配 0.20 的基准值。
- **V3**：将 LYAP_REF 键与界面读数统一升级为 toFixed(3)（0.190/0.200/0.220），消除中间步长误匹配，Node VM 复验通过。

## 权威参考资料

- [Sprott, J. C. (1994) — Some Simple Chaotic Flows, Physical Review E 50(2), R647–R650](https://doi.org/10.1103/PhysRevE.50.R647)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows, World Scientific](https://sprott.physics.wisc.edu/chaostsa/)
- [Strogatz, S. H. (2015) — Nonlinear Dynamics and Chaos (2nd ed.), Westview Press](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
