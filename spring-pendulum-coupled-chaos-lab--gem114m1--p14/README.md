# 二维弹性弹簧摆 2:1 自共振能量交换与 Benettin Lyapunov 混沌实验室

- **项目 ID**: `spring-pendulum-coupled-chaos-lab--gem114m1--p14`
- **所属批次**: `20270102-gem-114m1`（槽位 `P14`）
- **分类**: A. 数学几何与混沌动力学可视化
- **当前状态**: 已完成（`V3`，独立评审 1 份）

## 简介与核心验证

二维弹性弹簧摆耦合哈密顿动力学交互模拟器，采用四阶 Runge-Kutta 积分器精确追踪径向/角向能量周期性拍频交换（2:1 内共振 k=3mg/L₀=29.43）及大振幅混沌轨迹，配套 Python 脚本验证哈密顿能量守恒（max|ΔE|<5e-6）与最大 Lyapunov 指数。

## 运行与验证

在浏览器中打开 `index.html`

## V0–V3 迭代记录

- **V0**: 完成历史 1,808 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**: 完成核心源码、自测验证脚本及探索实验图表。
- **V2**: 完成 1 名独立只读子智能体评审。
- **V3**: 依据独立评审 #1 意见，将 2:1 自共振预设修正为精确解析值 k=29.43（3mg/L₀，对应 L_eq=4/3、ω_r/ω_θ=2.00000）、消除隐式 DOM 全局变量并同步修正 verify_spring_pendulum.py，能量守恒复验全部 <4.2e-6。

## 权威参照

- [Vitt, A. & Gorelik, G. (1933) — Oscillations of an Elastic Pendulum as an Example of the Oscillations of Two Parametrically Coupled Linear Systems](https://en.wikipedia.org/wiki/Elastic_pendulum)
- [Lynch, P. (2002) — Resonant Motions of the Three-Dimensional Elastic Pendulum, Int. J. Non-Linear Mechanics 37(2): 345–367](https://doi.org/10.1016/S0020-7462(00)00121-9)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica 15: 9–20](https://doi.org/10.1007/BF02128236)
