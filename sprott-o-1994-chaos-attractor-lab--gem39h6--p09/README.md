# Sprott Case O (1994) 混沌吸引子交互实验室

- **批次 / 槽位**：`20261231-gem-39h6` / `P09`
- **类别**：A（交互数学曲线与混沌动力学可视化）
- **入口文件**：`index.html`
- **独立评审**：1 人次（已完成 V0—V3 闭环）

## 项目摘要

交互式探索 Sprott (1994) Case O 三维自治混沌系统（ẋ=y, ẏ=x−z, ż=x+xz+ay），滑块区间 [2.66, 2.86] 全部 21 档经 RK4 验证有界，经典参数 a=2.70 下最大李雅普诺夫指数 λ₁=0.0414>0，画布支持自动居中与自适应缩放。

## V3 评审修复与复验

V1 数值扫描发现 a<=2.65 存在发散区，已收紧滑块与验证器区间至全有界 [2.66, 2.86]（21/21 有界，λ₁(2.70)=0.0414>0）；V2 独立评审 PASS。

## 权威参照

- [Sprott, J. C. (1994) — Some Simple Chaotic Flows, Physical Review E 50(2)](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.50.R647)
- [Sprott, J. C. — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/eligchaos.htm)
- [Scholarpedia — Lyapunov Exponents](http://www.scholarpedia.org/article/Lyapunov_exponents)
