# P09 · Li–Tang–Chen (2005) 4D 超混沌吸引子 RK4 投影与最大李雅普诺夫指数实验室

- **项目 ID**：`chen-4d-hyperchaos-attractor-lab--gem70s4--p09`
- **所属批次**：`20261231-gem-70s4`（阶段 `V3` · 状态 `已完成`）
- **分类**：A · 经典数学曲线、微分几何与空间动力学可视化
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否

## 项目概述

纯前端零依赖 Li–Tang–Chen (2005) 四维超混沌系统（a=35, b=3, c=12, d=7, r∈[0.085, 0.798]）RK4 数值积分与 3D 交互投影实验室，实时计算 Benettin 切向量重归一化最大李雅普诺夫指数 λ₁ 与轨道包络半径。

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,104 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：Node 实测 r=0.3/0.5/0.7 时 λ₁=+0.50717/+0.50494/+0.46380、maxR=124.49/172.89/126.94，数值稳定无发散。
- **V3**：复验 4D 动力学参数边界与 3D 投影交互，通过全库合规检查。

## 权威参考参照

- [Li, Y., Tang, W. K. S., & Chen, G. (2005) — Generating Hyperchaos via State Feedback Control, IJBC 15(10)](https://doi.org/10.1142/S0218127405013988)
- [Chen, G., & Ueta, T. (1999) — Yet Another Chaotic Attractor, IJBC 9(7), 1465–1466](https://doi.org/10.1142/S0218127499001024)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica 15](https://doi.org/10.1007/BF02128236)
