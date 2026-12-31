# Vallis (1986) 厄尔尼诺海气耦合混沌动力学实验室

- **项目编号**：`vallis-elnino-ocean-chaos-lab--gem75x9--p14`（Batch `20270101-gem-75x9` / `P14`）
- **类别**：A · 交互几何、混沌动力学与可视化实验室
- **入口文件**：`index.html`
- **独立评审**：1 名独立评审员已完成审阅并复验通过（V3）

## 项目简介

基于 Vallis (1986) 热带太平洋简化海气耦合三维自治模型的交互式混沌相空间与东西温差时间序列工作室，配套 Benettin Lyapunov 指数验证脚本（verify_vallis.py），实测 B=90/102/120 对应 λ₁=+0.52482/+0.51927/+0.59531。

## V0–V3 迭代记录

- **V0**：完成历史 1,184 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：核验 Vallis 方程组、双翼奇异吸引子演化及 verify_vallis.py 计算的三组正 λ₁ 结果准确无误。
- **V3**：保持完整实现与验证脚本同步，复核参数 B=90/102/120 混沌态与温度距平视图无回归。

## 权威参考资料

- [Vallis, G. K. (1986) — El Niño: A Chaotic Dynamical System?, Science 232(4747), 243–245](https://doi.org/10.1126/science.232.4747.243)
- [Vallis, G. K. (1988) — Conceptual Models of El Niño and the Southern Oscillation, JGR Oceans](https://doi.org/10.1029/JC093iC11p13979)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica](https://doi.org/10.1007/BF02128236)
