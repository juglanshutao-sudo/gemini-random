# Sprott Case E 极简三维混沌吸引子与 Benettin Lyapunov 实验室

- **项目 ID**：`sprott-case-e-minimal-chaos-lab--gem59e2--p09`
- **所属批次**：`20261231-gem-59e2`（P09）
- **分类**：E · 混沌动力系统、数值积分与数据结构引擎
- **入口文件**：`index.html`
- **阶段状态**：`V3`（已完成）

## 简介与实测结果

离线交互式三维投影可视化与 RK4 数值分析 J. C. Sprott (1994) 极简代数混沌系统 Case E（x'=yz, y'=x²-y, z'=1-ax），配套 Python Benettin 最大 Lyapunov 指数验证器 `verify_sprott_e.py`，实测 a=3.8/4.0/4.2 下 λ₁ = +0.08684 / +0.07764 / +0.10205。

## 迭代记录（V0–V3）

- **V0**：完成历史 928 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：独立评审员 A 审核 PASS_WITH_FIXES：复现三组参数最大 Lyapunov 指数与轨道有界性完全一致，建议在 `verify_sprott_e.py` 中对 `d == 0.0` 增加防 `math.log(0)` 保护。
- **V3**：在 `verify_sprott_e.py` 中新增 `d == 0.0` 重置微扰保护并复跑三组参数（λ₁=+0.08684/+0.07764/+0.10205，maxR=5.300/5.597/6.384）全部通过。

## 权威参照（≥ 3 项）

- [Sprott, J. C. (1994) — Some Simple Chaotic Flows, Physical Review E 50(2), R647](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.50.R647)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica 15](https://link.springer.com/article/10.1007/BF02128236)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows, World Scientific](https://www.worldscientific.com/worldscibooks/10.1142/7183)
