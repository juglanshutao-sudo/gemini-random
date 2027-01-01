# Muthuswamy-Chua (2010) 最简忆阻器混沌电路 3D 实验室

- **项目编号**：`muthuswamy-chua-2010-memristor-chaos-lab--gem81d6--p14`
- **所属批次**：`20270101-gem-81d6`（槽位 `P14`，类别 `A`）
- **主入口**：`index.html / verify_muthuswamy_chua.py`
- **独立评审数**：1
- **状态**：已完成

## 项目简介

纯前端 3D 投影 Muthuswamy-Chua 三元件最简忆阻器混沌电路（ẋ=y, ẏ=−x/3+y/2−y·z²/2, ż=−y−αz+yz）实时仿真工作室，配套 Python RK4 + Benettin Lyapunov 指数验证脚本证实 α=0.55/0.58/0.60 时最大指数 λ₁=+0.02713/+0.01660/+0.03463 且有界（maxR≤3.091）。

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：完成核心功能、规则集或 12 种子基准实验实现与首轮自测。
- **V2**：完成 1 名独立评审员代码与实验审查。
- **V3**：Reviewer-A 审阅结论 PASS：三元件忆阻器微分方程实现与 Benettin Lyapunov 指数验证（α=0.55/0.58/0.60 → λ₁>0, maxR≤3.091）准确无误。

## 权威参考资料

- [Muthuswamy & Chua (2010) — Simplest Chaotic Circuit (Int. J. Bifurcation and Chaos)](https://www.worldscientific.com/doi/abs/10.1142/S0218127410027076)
- [Chua (1971) — Memristor: The Missing Circuit Element (IEEE Trans. Circuit Theory)](https://ieeexplore.ieee.org/document/1083337)
- [Wikipedia — Memristor Chaotic Circuits](https://en.wikipedia.org/wiki/Memristor)
