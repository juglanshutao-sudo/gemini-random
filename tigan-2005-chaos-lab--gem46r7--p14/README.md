# Tigan（2005）三维广义混沌吸引子动力学实验室

- **项目编号**：`tigan-2005-chaos-lab--gem46r7--p14`（批次 `20261231-gem-46r7` · 槽位 `P14`）
- **分类**：A · 交互式代数曲线与混沌动力系统工作室
- **状态**：已完成（V0–V3，独立评审 1 份）
- **入口文件**：`index.html`

## 项目概述

交互式 RK4 积分模拟 Tigan（2005）三维混沌系统，含独立 Python 验证器 verify_tigan.py 校验 5/5 参数有界与最大李雅普诺夫指数。

## V3 独立评审修复记录

V3 修复 Benettin 算法瞬态阶段未重正化导致的 +25.5% 偏差（c=30 时修正后 λ₁=0.3933，5/5 有界）。

## 权威参照（References）

- [G. Tigan, Analysis of a Dynamical System Derived from the Lorenz System (Sci. Bull. Politehnica Univ. Timisoara, 2005)](https://arxiv.org/abs/math/0502235)
- [G. Benettin et al., Lyapunov Characteristic Exponents for Smooth Dynamical Systems (Meccanica, 1980)](https://link.springer.com/article/10.1007/BF02128236)
- [S. H. Strogatz, Nonlinear Dynamics and Chaos (CRC Press)](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
