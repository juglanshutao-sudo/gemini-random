# Ueda (1979) 日式受迫非线性振子混沌实验室

- **批次 / 槽位**：`20270101-gem-83f8` / `P14`
- **分类**：Cat A | **探索项目**：否 | **真实需求证据**：否 | **独立评审**：1 名
- **入口文件**：`index.html / verify_ueda.py`
- **当前状态**：已完成（V0 → V3 全周期闭环）

## 项目简介

纯前端 Ueda 振子 x'' + k·x' + x³ = B·cos(t)（k=0.05）相空间轨迹与 2π 周期频闪 Poincaré 截面交互实验室，配套 Python 切空间 Lyapunov 验证器实测 B=6.5/7.5/8.5 对应 λ₁=+0.07641 / +0.06063 / −0.02104（精确捕捉混沌窗口到周期窗口的转迁），V3 对齐初始条件 (2.5, 0.0) 消除多稳态吸引子漂移。

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心算法/交互界面/安全规则集并完成首轮自动化自测与基准实验。
- **V2**：组织 1 名独立评审员开展代码、实验与安全审查。
- **V3**：独立评审 Reviewer-A 复验 verify_ueda.py（B=6.5/7.5/8.5 对应 λ₁=+0.07641/+0.06063/-0.02104）并指出前端初值 (1.0, 0.0) 与验证器 (2.5, 0.0) 在多稳态参数区可能落入不同吸引域 → V3 已统一前端初值为 (2.5, 0.0)。

## 参考资料

- [Ueda (1979) — Randomly Transitional Phenomena in the System Governed by Duffing's Equation (J. Stat. Phys.)](https://link.springer.com/article/10.1007/BF01011512)
- [Scholarpedia — Ueda Oscillator](http://www.scholarpedia.org/article/Ueda_oscillator)
- [Thompson & Stewart — Nonlinear Dynamics and Chaos (Wiley)](https://www.wiley.com/en-us/Nonlinear+Dynamics+and+Chaos%2C+2nd+Edition-p-9780471876847)
