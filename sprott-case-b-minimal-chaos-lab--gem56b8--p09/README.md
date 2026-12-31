# Sprott Case B (1994) 极简 5 项混沌系统相空间与 Lyapunov 实验室

- **项目 ID**：`sprott-case-b-minimal-chaos-lab--gem56b8--p09`
- **批次号**：`20261231-gem-56b8`（槽位 `P09`）
- **分类**：A · 数学几何与非线性动力系统交互实验室
- **入口文件**：`index.html`
- **状态**：已完成（V3，独立评审 1 份）

## 项目摘要

Sprott (1994) 极简五项混沌流（dx=a·yz, dy=x−y, dz=1−xy）交互式 RK4 相空间投影端与 Benettin 最大 Lyapunov 指数 Python 验证器，实测 a=0.8/1.0/1.2 时 λ₁=+0.16530/+0.20575/+0.24632，与文献基准 λ₁≈0.210 高度一致。

## V0–V3 迭代记录

- **V0**：完成历史 880 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 1 名独立只读评审员代码与结果审查。
- **V3**：独立评审员 A 审查通过（PASS_WITH_MINOR），复验 3 组参数正 Lyapunov 指数与相空间轨迹完全一致（注明 Lyapunov 数值由配套 Python 验证器离线精确计算）。

## 权威参照（≥ 3 项）

- [Sprott, J. C. (1994) — Some Simple Chaotic Flows, Physical Review E 50(2), R647](https://doi.org/10.1103/PhysRevE.50.R647)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows, World Scientific](https://doi.org/10.1142/7183)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://doi.org/10.1007/BF02128236)
