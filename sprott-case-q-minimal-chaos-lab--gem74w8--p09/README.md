# P09 · Sprott Case Q 极简三维混沌吸引子与 Benettin λ₁ 实验室

- **项目 ID**：`sprott-case-q-minimal-chaos-lab--gem74w8--p09`
- **所属批次**：`20270101-gem-74w8`（`gem74w8`）
- **分类**：A · 交互几何、混沌动力学与可视化实验室
- **状态**：已完成（V3）
- **独立评审人数**：1 名
- **入口文件**：`index.html`
## 项目简介

基于 J. C. Sprott (1994) Case Q 极简三维混沌系统（dx/dt=-z, dy/dt=x-y, dz/dt=a·x+y²+0.5z）的交互相空间实验室，支持参数 a 实时扫描与 RK4 轨迹渲染；配套 verify_sprott_q.py 实测 a=3.08/3.10/3.15 时最大 Lyapunov 指数 λ₁=+0.10809/+0.07444/+0.04825（最大半径 maxR=9.340/9.362/9.654）。

## V0–V3 迭代与独立评审记录

1. **V0**：完成历史 1,168 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值验证/12 种子基准实验。
3. **V2（独立评审）**：独立评审员 A 评 PASS（通过）：复运行 verify_sprott_q.py 确认三组参数 λ₁ 均为正且轨道有界，前端 RK4 积分与实时 Benettin 估计一致。
4. **V3（修复与复验）**：保留经数值校验的核心代码，完善项目文档与元数据。

## 运行方式

在浏览器打开 `index.html` 探索相空间投影与参数预设；运行 `python3 verify_sprott_q.py` 复现 Benettin λ₁ 数值验证。

## 权威参考资料

- [Sprott, J. C. (1994) — Some simple chaotic flows, Phys. Rev. E 50(2), R647](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.50.R647)
- [Sprott, J. C. — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/chaos/elegchaos.htm)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://link.springer.com/article/10.1007/BF02128236)
