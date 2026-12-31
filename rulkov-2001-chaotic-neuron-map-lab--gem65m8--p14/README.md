# Rulkov (2001) 混沌脉冲神经元二维离散映射交互与李雅普诺夫指数实验室

- **项目编号**：`rulkov-2001-chaotic-neuron-map-lab--gem65m8--p14`
- **所属批次**：`20261231-gem-65m8`（槽位 `P14`）
- **类别**：A · 数学曲线、几何可视化与非线性动力系统交互工作室
- **入口文件**：`index.html`
- **独立评审数**：1

## 项目简介

基于 Rulkov (2001, PRL) 经典二维快慢离散神经元映射的交互式动力学仿真实验室与 Python 验证器（verify_rulkov.py），实时绘制静息态、规则簇发放与混沌簇发放波形、相平面轨线及最大李雅普诺夫指数 λ₁（α=4.1/4.3/4.5 对应 λ₁=+0.28962/+0.28950/+0.30050）。

## 实测验证结果

α=4.1/4.3/4.5 最大李雅普诺夫指数 λ₁=+0.28962 / +0.28950 / +0.30050；verify_rulkov.py 退出码 0。

## V0—V3 迭代记录

- **V0**：完成历史 1,024 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS（附小幅鲁棒性建议）：核验 verify_rulkov.py 与前端 λ₁ 数值吻合（α=4.1/4.3/4.5: +0.28962/+0.28950/+0.30050），建议为切向量归一化增加 norm>0 防护并放宽画布 y 轴范围至 [-4.0, 2.0] 以免 α∈[3.8,4.0] 时下沿截断。
- **V3**：已补齐 norm>0 防护与 y 轴 [-4.0, 2.0] 视野扩展，复跑 verify_rulkov.py 通过（RULKOV VERIFIER PASS）。

## 参考资料

- [Rulkov, N. F. (2001) — Regularization of Synchronized Chaotic Bursts, Physical Review Letters 86(1), 183–186](https://doi.org/10.1103/PhysRevLett.86.183)
- [Rulkov, N. F. (2002) — Modeling of Spiking-Bursting Neural Behavior Using Two-Dimensional Map, Physical Review E 65, 041922](https://doi.org/10.1103/PhysRevE.65.041922)
- [Izhikevich, E. M. (2007) — Dynamical Systems in Neuroscience, MIT Press](https://www.izhikevich.org/publications/dsn.pdf)
