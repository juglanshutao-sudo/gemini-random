# Izhikevich (2003) 脉冲神经元皮层放电模式实验室

- **项目编号**：`izhikevich-2003-spiking-neuron-lab--gem88k3--p14`
- **所属批次**：`20270101-gem-88k3` (`P14`)
- **类别**：E — 科学计算与非线性动力学仿真实验室
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目摘要

交互式计算神经科学仿真实验室，完整复现 Izhikevich (2003) 二维混合脉冲神经元模型（RS 规则放电、IB 内在簇放电、CH 颤振放电、FS 快速放电），绘制膜电位 v(t) 波形与 (v,u) 恢复相平面轨迹，实时统计平均放电率与 ISI；300ms 脉冲计数与 verify_izhikevich.py 精确一致（RS=7, IB=11, CH=27, FS=35）。

## 迭代记录（V0—V3）

- **V0**：完成历史 1,392 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成可运行核心实现、自动化自测脚本（及探索实验 12 种子对照基准与可视化图表）。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：根据独立评审意见完成 V3 修复：将前端数值步长与阶跃电流协议严格对齐 verify_izhikevich.py（dt=0.25ms 双半步积分，t=0 注入电流），Node 复验 RS=7, IB=11, CH=27, FS=35 与 Python 校验器零偏差。

## 权威参考（≥3）

- [Izhikevich, E. M. (2003) — Simple Model of Spiking Neurons, IEEE Transactions on Neural Networks 14(6): 1569-1572](https://doi.org/10.1109/TNN.2003.820440)
- [Izhikevich, E. M. (2007) — Dynamical Systems in Neuroscience: The Geometry of Excitability and Bursting, MIT Press](https://mitpress.mit.edu/9780262090438/dynamical-systems-in-neuroscience/)
- [Scholarpedia — Izhikevich Model Reference](http://www.scholarpedia.org/article/Izhikevich_model)
