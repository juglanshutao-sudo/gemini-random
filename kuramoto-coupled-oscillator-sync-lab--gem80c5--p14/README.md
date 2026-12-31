# Kuramoto 耦合振子群体同步相变 (K_c = √(8/π)) 交互动力学实验室

- **项目编号**：`kuramoto-coupled-oscillator-sync-lab--gem80c5--p14`（批次 `20270101-gem-80c5` / 槽位 `P14`）
- **类别**：Category A | **探索项目**：否 | **真实需求证据**：否 | **独立评审数**：1
- **入口文件**：`index.html / verify_kuramoto.py`

## 项目简介
交互式 Kuramoto 全局耦合振子相位同步实验室（N 振子 RK4 积分），实时呈现单位圆相位分布、序参量 R(t) 演化曲线与理论临界耦合强度 K_c=√(8/π)≈1.5958 相变对比，配套 Python 数值验证器。

## V0–V3 迭代与复验记录
- **V0**：完成立项登记、需求/文献对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并完成首轮自动化测试与基准运行。
- **V2**：组织独立子智能体评审（共 1 名评审员）。
- **V3**：Reviewer-A 审阅结论 PASS_WITH_MINOR → V3 复跑 verify_kuramoto.py 确认 K=0.50→R=0.1467、K=2.00→R=0.7296、K=4.00→R=0.9577 精确跨越理论阈值 K_c≈1.5958，Node VM 语法检查通过。

## 权威参照（≥ 3 项）
- [Strogatz (2000) — From Kuramoto to Crawford: Exploring the Onset of Synchronization (Physica D)](https://www.sciencedirect.com/science/article/abs/pii/S0167278900000944)
- [Acebrón et al. (2005) — The Kuramoto Model: A Simple Paradigm for Synchronization Phenomena (Rev. Mod. Phys.)](https://journals.aps.org/rmp/abstract/10.1103/RevModPhys.77.137)
- [Wikipedia — Kuramoto Model](https://en.wikipedia.org/wiki/Kuramoto_model)
