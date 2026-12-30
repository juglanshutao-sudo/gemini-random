# Sprott Case P (1994) 混沌吸引子交互实验室

- **批次 / 槽位**：`20261231-gem-39h6` / `P14`
- **类别**：A（交互数学曲线与混沌动力学可视化）
- **入口文件**：`index.html`
- **独立评审**：1 人次（已完成 V0—V3 闭环）

## 项目摘要

交互式探索 Sprott (1994) Case P 三维自治混沌系统（ẋ=ay+z, ẏ=−x+y², ż=x+y），滑块区间 [2.60, 2.80] 全 21 档经 RK4 验证有界，经典参数 a=2.70 下 λ₁=0.0834>0，实时显示解析散度 2y 与自适应投影画布。

## V3 评审修复与复验

V2 独立评审 PASS：verify_sprott_p.py 21/21 有界与 λ₁(2.70)=0.0834>0 全部通过，自动居中缩放逻辑稳健。

## 权威参照

- [Sprott, J. C. (1994) — Some Simple Chaotic Flows, Physical Review E 50(2)](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.50.R647)
- [Sprott, J. C. — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/eligchaos.htm)
- [Wikipedia — List of chaotic maps and flows](https://en.wikipedia.org/wiki/List_of_chaotic_maps)
