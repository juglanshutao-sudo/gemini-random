# Sprott Case S (1994) 极简混沌系统相空间与 Lyapunov 实验室

- **批次 / 槽位**：`20261231-gem-72u6` / `P14`
- **分类**：A · 数学几何可视化、动力系统与混沌实验室
- **状态**：已完成（`V3`）
- **独立评审数**：1 名
- **入口文件**：`index.html`

## 项目简介

J. C. Sprott (1994) 极简混沌系统 Case S（dx=−x−ay, dy=x+z², dz=1+x）交互相空间实验室与 Python Benettin 最大 Lyapunov 指数验证器；a=3.80/4.00/4.20 实测 λ₁ = +0.20264 / +0.21973 / +0.06009，maxR ≤ 4.790。

## 实测验证结果

python3 verify_sprott_s.py 实测 a=3.80/4.00/4.20: λ₁=+0.20264/+0.21973/+0.06009, maxR≤4.790。

## 独立评审与 V3 修复记录

- **V2 独立评审**：独立评审员 A 评 PASS_WITH_FIXES：指出 P14 交互页与校验脚本缺少与 P09 对等的 Number.isFinite / r>50 发散保护与 d<=0 除零保护。
- **V3 修复与复验**：在 index.html 与 verify_sprott_s.py 中补齐有限值/发散（r>50）保护与 d<=0 除零重置逻辑并复验三组参数通过。

## 参考资料

- [Sprott, J. C. (1994) — Some simple chaotic flows, Phys. Rev. E 50, R647](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.50.R647)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows, World Scientific](https://www.worldscientific.com/worldscibooks/10.1142/7183)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://link.springer.com/article/10.1007/BF02128236)
