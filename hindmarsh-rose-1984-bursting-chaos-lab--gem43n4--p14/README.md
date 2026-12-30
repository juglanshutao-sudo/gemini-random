# Hindmarsh-Rose（1984）神经元簇发放混沌动力学实验室

- **项目编号**：`hindmarsh-rose-1984-bursting-chaos-lab--gem43n4--p14`（Batch `20261231-gem-43n4` / `P14`）
- **分类**：A — 交互式数学/几何/混沌可视化工作室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

复现 Hindmarsh-Rose (1984) 三维快慢神经簇发放方程（ẋ=y-ax³+bx²-z+I, ẏ=c-dx²-y, ż=r(s(x-x_R)-z)），支持刺激电流 I 与慢变量 r 交互调参及 3D 相轨/膜电位波形实时渲染，附验证脚本（7/7 预设轨线有界，λ₁≈0.0099）。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 672 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V2 独立评审 #1 通过（PASS）；verify_hr.py 确认 7/7 轨线有界、最大 Lyapunov 指数 λ₁=0.0099。

## 权威参考（≥3）

- [J. L. Hindmarsh & R. M. Rose, A model of neuronal bursting using three coupled first order differential equations (Proc. R. Soc. B, 1984)](https://royalsocietypublishing.org/doi/10.1098/rspb.1984.0024)
- [E. M. Izhikevich, Dynamical Systems in Neuroscience (MIT Press, 2007)](https://www.izhikevich.org/publications/dsn.pdf)
- [Wikipedia: Hindmarsh–Rose Model](https://en.wikipedia.org/wiki/Hindmarsh%E2%80%93Rose_model)
