# P09 · Sprott Case L 极简混沌自治系统 RK4 相空间与最大李雅普诺夫指数实验室

- **项目 ID**：`sprott-case-l-minimal-chaos-lab--gem69r3--p09`
- **所属批次**：`20261231-gem-69r3`（阶段 `V3` · 状态 `已完成`）
- **分类**：A · 经典数学曲线、微分几何与空间动力学可视化
- **入口文件**：`index.html`
- **独立评审人数**：1

## 简介

纯前端 Sprott Case L 三维极简混沌系统（x'=y+3.9z, y'=0.9x²-y, z'=1-x）交互式数值实验室，基于 RK4 积分与 Benettin 切向量重归一化计算最大李雅普诺夫指数（参数 a=3.88/3.90/3.92 实测 λ₁=+0.08863/+0.06104/+0.03043，maxR=39.964/38.312/36.918）并提供三维旋转相图。

## 迭代与独立评审记录

- **V0**：完成历史 1,088 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：RK4 积分器、Benettin 切向量重归一化及三组参数预设下的正李雅普诺夫指数与吸引子边界核验无误。
- **V3**：保留经验证的零缺陷实现并补齐项目元数据与数值复核记录。

## 参考资料

- [Sprott, J. C. (1994) — Some Simple Chaotic Flows, Physical Review E 50(2), R647–R650](https://doi.org/10.1103/PhysRevE.50.R647)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica 15, 9–20](https://doi.org/10.1007/BF02128236)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows, World Scientific](https://sprott.physics.wisc.edu/eligchaos.htm)
