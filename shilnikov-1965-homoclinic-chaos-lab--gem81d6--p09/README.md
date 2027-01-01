# Shilnikov (1965) 同宿鞍焦混沌动力学 3D 实验室

- **项目编号**：`shilnikov-1965-homoclinic-chaos-lab--gem81d6--p09`
- **所属批次**：`20270101-gem-81d6`（槽位 `P09`，类别 `A`）
- **主入口**：`index.html / verify_shilnikov.py`
- **独立评审数**：1
- **状态**：已完成

## 项目简介

交互式 3D 投影 Shilnikov 同宿鞍焦混沌系统（ẋ=y, ẏ=z, ż=−az−by+cx−x³）与 RK4 轨迹演化工作室，配套 Python Benettin Lyapunov 指数验证脚本证实 c=0.50/0.54/0.58 时最大指数 λ₁=+0.06434/+0.04043/+0.09357 且轨道有界（maxR≤1.737）。

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：完成核心功能、规则集或 12 种子基准实验实现与首轮自测。
- **V2**：完成 1 名独立评审员代码与实验审查。
- **V3**：Reviewer-A 审阅结论 PASS：RK4 积分与 Benettin Lyapunov 正指数验证（c=0.50/0.54/0.58 → λ₁>0, maxR≤1.737）及前端 3D 投影交互一致。

## 权威参考资料

- [Shilnikov (1965) — A Case of the Existence of a Denumerable Set of Periodic Motions (Soviet Math. Dokl.)](https://en.wikipedia.org/wiki/Shilnikov_phenomenon)
- [Scholarpedia — Shilnikov Saddle-Focus Homoclinic Orbit](http://www.scholarpedia.org/article/Shilnikov_bifurcation)
- [Arneodo, Coullet & Tresser (1981) — Possible New Strange Attractors with Spiral Structure (Commun. Math. Phys.)](https://link.springer.com/article/10.1007/BF01941659)
