# Sprott Case F 极简三维混沌系统相图与李雅普诺夫实验室

- **项目编号**：`sprott-case-f-minimal-chaos-lab--gem61g4--p09`（批次 `20261231-gem-61g4` · 槽位 `P09`）
- **分类**：B · 唯一解离散逻辑谜题与动力系统实验室
- **入口文件**：`index.html`
- **独立评审数**：1
- **当前阶段**：V3（已完成）
## 项目概述

交互式探索 J. C. Sprott (1994) 极简混沌系统 Case F（dx/dt=y+z, dy/dt=-x+ay, dz/dt=x²-z），支持 RK4 实时积分与 Benettin 法估算最大李雅普诺夫指数 λ₁，并附 `verify_sprott_f.py` 独立核验三组预设参数（a=0.47/0.49/0.50，λ₁=+0.09337/+0.10836/+0.13969，maxR=5.135/6.055/6.212）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 960 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/基准验证与图表生成。
- **V2**：独立评审员 A 评定 PASS：三组预设参数均在吸引子有界域内且 `λ₁ > 0`，前端与 Python 校验器数值一致，交互流畅无缺陷。
- **V3**：复验 `verify_sprott_f.py` 确认三组参数有界性与正李雅普诺夫指数一致，完成元数据归档。

## 权威参考资料

- [Sprott, J. C. (1994) — Some Simple Chaotic Flows, Physical Review E 50(2):R647–R650](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.50.R647)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica 15:9–30](https://link.springer.com/article/10.1007/BF02128236)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows, World Scientific](https://sprott.physics.wisc.edu/eligchaos.htm)
