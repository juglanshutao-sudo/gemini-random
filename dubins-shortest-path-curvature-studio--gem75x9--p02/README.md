# Dubins (1957) 最短有界曲率路径交互工作室

- **项目编号**：`dubins-shortest-path-curvature-studio--gem75x9--p02`（Batch `20270101-gem-75x9` / `P02`）
- **类别**：A · 交互几何、混沌动力学与可视化实验室
- **入口文件**：`index.html`
- **独立评审**：1 名独立评审员已完成审阅并复验通过（V3）

## 项目简介

交互式 Dubins 最短路径求解器，解析枚举 LSL/RSR/LSR/RSL/RLR/LRL 全部 6 类候选字，在给定最小转弯半径 ρ 下精确求出全局最短有界曲率路径并实时校核终点位姿几何残差。

## V0–V3 迭代记录

- **V0**：完成历史 1,184 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 NEEDS_FIX（轻微界面文案）：核验 6 类 Dubins 候选字解析解与终点残差正确；指出预设按钮 (4.5,1.2,25,-35,1.0) 的最优解实际为 RSR（L=4.7799），按钮文案误标为 LSR。
- **V3**：将对应预设按钮文案修正为「RSR 远距转弯」，并通过 Node VM 复核 6 类候选字最优解与按钮标签一致性。

## 权威参考资料

- [Dubins, L. E. (1957) — On Curves of Minimal Length with a Constraint on Average Curvature, Amer. J. Math.](https://www.jstor.org/stable/2372560)
- [Shkel, A. M. & Lumelsky, V. (2001) — Classification of the Dubins Set, Robotics and Autonomous Systems](https://doi.org/10.1016/S0921-8890(00)00127-5)
- [LaValle, S. M. — Planning Algorithms, Ch. 15.3.1 Dubins Curves](https://lavalle.pl/planning/)
