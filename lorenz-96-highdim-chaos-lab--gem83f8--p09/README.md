# Lorenz-96 (1996) 五维环耦合大气混沌动力学实验室

- **批次 / 槽位**：`20270101-gem-83f8` / `P09`
- **分类**：Cat A | **探索项目**：否 | **真实需求证据**：否 | **独立评审**：1 名
- **入口文件**：`index.html / verify_lorenz96.py`
- **当前状态**：已完成（V0 → V3 全周期闭环）

## 项目简介

五维周期环耦合大气动力学系统 dxᵢ/dt = (xᵢ₊₁ − xᵢ₋₂)xᵢ₋₁ − xᵢ + F 的交互相空间投影与 Python 切空间正交化最大 Lyapunov 指数验证器（F=6/8/10/12 实测 λ₁ = +0.00179 / +0.43924 / +0.90659 / +1.46545），V3 新增 F=12.0 预设与动态包围盒居中缩放。

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心算法/交互界面/安全规则集并完成首轮自动化自测与基准实验。
- **V2**：组织 1 名独立评审员开展代码、实验与安全审查。
- **V3**：独立评审 Reviewer-A 复验 verify_lorenz96.py（F=6/8/10/12 对应 λ₁=+0.00179/+0.43924/+0.90659/+1.46545）并指出高强迫 F=10/12 下固定缩放会裁剪画布 → V3 已增加 F=12.0 按钮并实现轨迹包围盒自适应居中缩放。

## 参考资料

- [Lorenz (1996) — Predictability: A Problem Partly Solved (ECMWF Seminar)](https://www.ecmwf.int/en/elibrary/75462-predictability-problem-partly-solved)
- [Karimi & Paul (2010) — Extensive Chaos in the Lorenz-96 Model (Chaos)](https://pubs.aip.org/aip/cha/article/20/4/043105/135147)
- [Wikipedia — Lorenz 96 Model](https://en.wikipedia.org/wiki/Lorenz_96_model)
