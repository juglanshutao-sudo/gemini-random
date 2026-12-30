# Sakarya 三维非线性混沌吸引子与散度数值实验室

- **项目 ID**：`sakarya-nonlinear-chaos-attractor-lab--gem27b4--p09`
- **所属批次**：`20261230-gem-27b4`（槽位 `P09`）
- **类别**：`F` — 非线性动力学与混沌系统仿真
- **当前阶段**：`V3`（已完成，独立评审数：1）
- **入口文件**：`index.html`

## 简介

三维耗散混沌系统 Sakarya（dx=-x+y+yz, dy=-x-y+axz, dz=z-bxy，恒定负散度 ∇·F=-1）交互式 RK4 轨线与 Benettin 最大 Lyapunov 指数实验室，附带 2D 滑块网格有界性校验脚本 verify_sakarya.py，实测全 20 组参数有界（默认 a=0.40, b=0.30 下 R_max=19.333, λ₁=0.2920）。

## 复现与验证

```bash
python3 verify_sakarya.py
```

## V0–V3 迭代与独立评审记录

- **V0**：与历史 416 个项目完成零重叠查重并在 `lab/coordination` 登记。
- **V1**：完成核心实现、单元测试/唯一解校验/12 种子对比实验与图表视觉审查。
- **V2**：完成 1 名独立只读子智能体代码与方法学审计。
- **V3**：独立评审 #3 PASS + 1 个 MINOR（校验脚本积分步数与 HTML 的 6500 步对齐）；V3 已对齐 6500 步并复验全 20 组 2D 滑块网格 100% 有界。

## 权威参照（≥ 3 项）

- [Sakarya, N. / Sprott, J. C. — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/chaos/)
- [Benettin, G. et al. (1980). Lyapunov Characteristic Exponents for Smooth Dynamical Systems. Meccanica](https://doi.org/10.1007/BF02128236)
- [Runge-Kutta methods — Wikipedia](https://en.wikipedia.org/wiki/Runge%E2%80%93Kutta_methods)
