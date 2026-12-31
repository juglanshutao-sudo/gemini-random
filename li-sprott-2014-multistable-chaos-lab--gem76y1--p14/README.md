# Li–Sprott (2014) 对称双翼混沌流交互仿真实验室

- **批次与槽位**：`20270101-gem-76y1` / `P14`
- **类别**：D（非线性动力学与混沌仿真）
- **状态**：已完成（V0–V3）
- **独立评审数**：1
## 项目概述

Li–Sprott (2014) 极简对称双翼混沌流（ẋ=y-x, ẏ=-xz, ż=xy-a）实时 3D 相空间交互仿真器，配套 RK4 + Benettin 最大 Lyapunov 指数数值验证脚本。

## 验证与复验结果

verify_li_sprott.py 复验通过：a∈{1.0,1.3,1.6} 下 λ₁=+0.18922 / +0.22973 / +0.25968，maxR=5.944 / 6.639 / 8.058。

## V3 独立评审修复记录

响应独立评审建议：清理 verify_li_sprott.py 顶部草稿式 docstring，补充 Benettin 重归一化 d > 0.0 防卫并复验通过。

## 权威参照（≥3）

- [Li, C. & Sprott, J. C. (2014) Chaotic Flows with a Single Nonquadratic Term — Physics Letters A](https://www.sciencedirect.com/science/article/abs/pii/S0375960114000838)
- [Sprott, J. C. (2010) Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/chaostsa/)
- [Wolf, A. et al. (1985) Determining Lyapunov Exponents from a Time Series — Physica D](https://www.sciencedirect.com/science/article/abs/pii/0167278985900119)
