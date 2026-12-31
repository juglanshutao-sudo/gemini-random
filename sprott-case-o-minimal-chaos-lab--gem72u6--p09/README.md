# Sprott Case O (1994) 极简混沌系统相空间与 Lyapunov 实验室

- **批次 / 槽位**：`20261231-gem-72u6` / `P09`
- **分类**：A · 数学几何可视化、动力系统与混沌实验室
- **状态**：已完成（`V3`）
- **独立评审数**：1 名
- **入口文件**：`index.html`

## 项目简介

J. C. Sprott (1994) 极简五项二次混沌系统 Case O（dx=y, dy=x−z, dz=x+xz+ay）交互相空间实验室与 Python Benettin 最大 Lyapunov 指数验证器，内置发散与除零保护；a=2.65/2.68/2.70 实测 λ₁ = +0.08208 / +0.07882 / +0.05332，maxR ≤ 2.134。

## 实测验证结果

python3 verify_sprott_o.py 实测 a=2.65/2.68/2.70: λ₁=+0.08208/+0.07882/+0.05332, maxR≤2.134。

## 独立评审与 V3 修复记录

- **V2 独立评审**：独立评审员 A 评 PASS（通过）：确认 RK4 积分器、Benettin 重归一化、发散/除零保护及三组参数 λ₁ > 0.05 且有界。
- **V3 修复与复验**：保留 V1 稳定核心，完成元数据、README 与目录归档复核。

## 参考资料

- [Sprott, J. C. (1994) — Some simple chaotic flows, Phys. Rev. E 50, R647](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.50.R647)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://link.springer.com/article/10.1007/BF02128236)
- [Sprott's Portal — Simple Chaotic Flows Catalog](https://sprott.physics.wisc.edu/chaos/abschaos.htm)
