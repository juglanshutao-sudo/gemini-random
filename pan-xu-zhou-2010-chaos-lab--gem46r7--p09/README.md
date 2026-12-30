# Pan-Xu-Zhou（2010）三维二次混沌吸引子动力学实验室

- **项目编号**：`pan-xu-zhou-2010-chaos-lab--gem46r7--p09`（批次 `20261231-gem-46r7` · 槽位 `P09`）
- **分类**：A · 交互式代数曲线与混沌动力系统工作室
- **状态**：已完成（V0–V3，独立评审 1 份）
- **入口文件**：`index.html`

## 项目概述

交互式 RK4 积分模拟 Pan-Xu-Zhou（2010）三维二次混沌吸引子，含独立 Python 验证器 verify_pan_xu_zhou.py 校验 5/5 参数有界与正李雅普诺夫指数。

## V3 独立评审修复记录

V3 修复 Benettin 算法瞬态阶段未重正化导致的 λ₁ 偏高问题，并在前端统一使用精确 b=8/3（c=18 时 λ₁=0.7792，5/5 有界）。

## 权威参照（References）

- [L. Pan, W. Zhou, J. Fang & D. Li, A New Three-Scroll Unified Chaotic System (Int. J. Nonlinear Sci., 2010)](https://www.worldscientific.com/doi/abs/10.1142/S0218127410027076)
- [G. Benettin et al., Lyapunov Characteristic Exponents for Smooth Dynamical Systems (Meccanica, 1980)](https://link.springer.com/article/10.1007/BF02128236)
- [J. C. Sprott, Chaos and Time-Series Analysis (Oxford Univ. Press)](https://sprott.physics.wisc.edu/chaos.htm)
