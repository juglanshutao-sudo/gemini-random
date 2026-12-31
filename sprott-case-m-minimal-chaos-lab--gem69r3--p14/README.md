# P14 · Sprott Case M 极简混沌自治系统 RK4 相空间与李雅普诺夫指数实验室

- **项目 ID**：`sprott-case-m-minimal-chaos-lab--gem69r3--p14`
- **所属批次**：`20261231-gem-69r3`（阶段 `V3` · 状态 `已完成`）
- **分类**：A · 经典数学曲线、微分几何与空间动力学可视化
- **入口文件**：`index.html`
- **独立评审人数**：1

## 简介

纯前端 Sprott Case M 三维极简混沌系统（x'=-z, y'=-x²-y, z'=a+1.7x+y）交互式数值实验室，支持参数 a=1.60/1.65/1.70 切换与三维相图旋转，实测最大李雅普诺夫指数 λ₁=+0.04010/+0.03296/+0.03930，吸引子半径 maxR=5.373/5.951/6.240。

## 迭代与独立评审记录

- **V0**：完成历史 1,088 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：三组参数下的 RK4 轨迹收敛至有界奇异吸引子，Benettin 切向量重归一化输出稳定正 λ₁。
- **V3**：保留经评审确认的零缺陷实现并补齐项目元数据与复核文档。

## 参考资料

- [Sprott, J. C. (1994) — Some Simple Chaotic Flows, Physical Review E 50(2), R647–R650](https://doi.org/10.1103/PhysRevE.50.R647)
- [Strogatz, S. H. (2015) — Nonlinear Dynamics and Chaos (2nd ed.), CRC Press](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos)
- [Wolf, A. et al. (1985) — Determining Lyapunov Exponents from a Time Series, Physica D 16(3), 285–317](https://doi.org/10.1016/0167-2789(85)90011-9)
