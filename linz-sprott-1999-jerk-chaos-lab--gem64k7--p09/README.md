# Linz-Sprott (1999) 最简混沌 Jerk 方程 3D 吸引子与 Lyapunov 谱实验室

- **项目编号**：`linz-sprott-1999-jerk-chaos-lab--gem64k7--p09`
- **所属批次**：`20261231-gem-64k7`（槽位 `P09`）
- **分类**：A · 数学曲线、几何与物理动力交互工作室
- **状态**：已完成（V3）
- **入口文件**：`index.html`

## 项目概述

交互式 3D Linz-Sprott (1999) 最简分段线性混沌 Jerk 系统（x''' = −A x'' − x' + |x| − 1）吸引子工作室，配套 Python RK4 + Benettin QR 验证器，实测 A=0.58/0.60/0.63 下 λ₁=+0.05447/+0.01252/+0.03881 且 maxR=3.115/3.063/2.986。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 1,008 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS_WITH_FIXES：运行 verify_linz_sprott.py 确认三组参数 λ₁ 均严格为正且轨道有界，建议补齐文档与引用。
- **V3**：保留经数值验证的 RK4 3D 交互相图与 Python QR 验证器，完善文档与元数据。

## 参考资料

- [Linz, S. J. & Sprott, J. C. (1999) — Elementary chaotic flow, Physics Letters A 259(3-4):240–245](https://doi.org/10.1016/S0375-9601(99)00450-8)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows, World Scientific](https://sprott.physics.wisc.edu/chaostsa/)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for smooth dynamical systems, Meccanica 15:9–20](https://doi.org/10.1007/BF02128236)
