# Lü（2002）桥接三维混沌吸引子动力学实验室

- **项目编号**：`lu-system-2002-chaos-lab--gem47s8--p09`（Batch `20261231-gem-47s8` · P09）
- **类别**：A — 交互式代数曲线与混沌动力系统工作室
- **入口文件**：`index.html`
- **独立评审**：1 名独立子智能体只读评审（V2 → V3 闭环修复）

## 项目简介

交互式 3D 投影可视化 Lü (2002) 桥接混沌系统 dx/dt=a(y-x), dy/dt=-xz+cy, dz/dt=xy-bz，集成全瞬态周期重正化 Benettin 最大 Lyapunov 指数估算与 Python 数值校验。

## V3 迭代与评审修复

V3 按独立评审移除未渲染 LaTeX 字符串并统一网页与验证脚本的瞬态/测量步数（3000/12000），经典参数 c=20 实测 λ1=1.4306。

## 权威参照

- [J. Lü & G. Chen, A New Chaotic Attractor Coined (Int. J. Bifurc. Chaos, 2002)](https://www.worldscientific.com/doi/abs/10.1142/S0218127402004620)
- [G. Benettin et al., Lyapunov Characteristic Exponents for Smooth Dynamical Systems (1980)](https://link.springer.com/article/10.1007/BF02128236)
- [Scholarpedia: Chaotic Attractors](http://www.scholarpedia.org/article/Attractor)
