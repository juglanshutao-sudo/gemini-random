# Wang-Sun 四翼混沌吸引子与散度数值实验室

- **项目 ID**：`wang-sun-fourwing-chaos-attractor-lab--gem27b4--p14`
- **所属批次**：`20261230-gem-27b4`（槽位 `P14`）
- **类别**：`F` — 非线性动力学与混沌系统仿真
- **当前阶段**：`V3`（已完成，独立评审数：1）
- **入口文件**：`index.html`

## 简介

Wang-Sun (2009) 三维二次四翼混沌系统（dx=ax+cyz, dy=bx+dy-xz, dz=ez+fxy，散度 a+d-1<0）离线交互式 RK4 轨线与 Lyapunov 指数实验室，附带 2D 滑块网格校验脚本 verify_wang_sun.py，实测全 16 组参数 9000 步有界（默认 a=0.20, d=-0.40 下 div=-1.20, R_max=2.078, λ₁=0.1058）。

## 复现与验证

```bash
python3 verify_wang_sun.py
```

## V0–V3 迭代与独立评审记录

- **V0**：与历史 416 个项目完成零重叠查重并在 `lab/coordination` 登记。
- **V1**：完成核心实现、单元测试/唯一解校验/12 种子对比实验与图表视觉审查。
- **V2**：完成 1 名独立只读子智能体代码与方法学审计。
- **V3**：独立评审 #3 PASS + 1 个 MINOR（校验脚本步数与 HTML 的 9000 步对齐）；V3 已对齐 9000 步并复验全 16 组 2D 滑块网格 100% 有界。

## 权威参照（≥ 3 项）

- [Wang, Z., Sun, Y., van Wyk, B. J., Qi, G. & van Wyk, M. A. (2009). A 3-D four-wing attractor and its analysis. Brazilian Journal of Physics](https://doi.org/10.1590/S0103-97332009000500007)
- [Multi-scroll / Four-wing attractor — Wikipedia](https://en.wikipedia.org/wiki/Multiscroll_attractor)
- [Benettin, G. et al. (1980). Lyapunov Characteristic Exponents for Smooth Dynamical Systems. Meccanica](https://doi.org/10.1007/BF02128236)
