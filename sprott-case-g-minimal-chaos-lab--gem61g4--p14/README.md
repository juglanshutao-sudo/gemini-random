# Sprott Case G 极简三维混沌系统相图与李雅普诺夫实验室

- **项目编号**：`sprott-case-g-minimal-chaos-lab--gem61g4--p14`（批次 `20261231-gem-61g4` · 槽位 `P14`）
- **分类**：B · 唯一解离散逻辑谜题与动力系统实验室
- **入口文件**：`index.html`
- **独立评审数**：1
- **当前阶段**：V3（已完成）
## 项目概述

交互式探索 J. C. Sprott (1994) 极简混沌系统 Case G（dx/dt=ax+z, dy/dt=xz-y, dz/dt=-x+y），提供 a=0.40/0.41/0.42 三组混沌预设、RK4 相空间实时投影与 Benettin 最大李雅普诺夫指数估算，并附 `verify_sprott_g.py` 独立核验（λ₁=+0.03992/+0.07657/+0.05567，maxR=3.639/3.862/4.063）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 960 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/基准验证与图表生成。
- **V2**：独立评审员 A 评定 PASS_WITH_FIXES：指出前端缺少 `a=0.42` 强混沌预设按钮且滑块上限 `0.415` 低于 Python 核验脚本的 `0.42`，并建议在 Benettin 重归一化时加 `d > 0` 除零保护。
- **V3**：补齐 `a=0.40 / 0.41 / 0.42` 三个预设按钮、将滑块上限提升至 `0.425` 并在重归一化处添加 `if (d > 0)` 防护，与 `verify_sprott_g.py` 核验范围完全对齐。

## 权威参考资料

- [Sprott, J. C. (1994) — Some Simple Chaotic Flows, Physical Review E 50(2):R647–R650](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.50.R647)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows, World Scientific](https://sprott.physics.wisc.edu/eligchaos.htm)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica 15:9–30](https://link.springer.com/article/10.1007/BF02128236)
