# Morris-Lecar (1981) 神经元分岔与相平面动力学实验室

- **项目编号**：`morris-lecar-1981-neuron-bifurcation-lab--gem82e7--p14`
- **所属批次**：`20270101-gem-82e7`（槽位 `P14`，类别 `A`）
- **入口文件**：`index.html / verify_morris_lecar.py`
- **独立评审人数**：1

## 简介

交互式 Morris-Lecar 1981 二维钙/钾离子通道神经元模型 RK4 仿真与 V-w 相平面（零斜线 + 极限环）实验室，覆盖静息态（I=60）、Hopf 分岔周期放电（I=110，13.33 Hz）到去极化阻滞（I=220，0.00 Hz）的完整动力学转变。

## 迭代与独立评审复验（V0–V3）

- **V0**：完成立项登记、文献/需求对照与原型骨架搭建。
- **V1**：完成核心实现与首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审员代码与实验审查。
- **V3**：Reviewer-A 检出 I=220 去极化阻滞态下峰值检测误将微弱波动计为 23.33 Hz → V3 已改为零电位上穿检测（prevV<0 && V>=0）配合振幅门限（amp>10 mV），Node VM 复验 I=60→0.00 Hz、I=110→13.33 Hz、I=220→0.00 Hz 全部准确。

## 参考资料

- [Morris & Lecar (1981) — Voltage Oscillations in the Barnacle Giant Muscle Fiber (Biophys. J. 35)](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC1327511/)
- [Rinzel & Ermentrout — Analysis of Neural Excitability and Oscillations](https://mitpress.mit.edu/9780262611374/methods-in-neuronal-modeling/)
- [Scholarpedia — Morris-Lecar Model](http://www.scholarpedia.org/article/Morris-Lecar_model)
