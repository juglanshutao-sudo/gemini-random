# Malkus (1972) 混沌水车相空间与 Lyapunov 实验室

- **项目编号**：`P09` / `malkus-waterwheel-1972-chaos-lab--gem85h0--p09`
- **所属批次**：`20270101-gem-85h0`（独立工作分支 `batch/20270101-gem-85h0`）
- **类别**：`A`（交互数学/逻辑/数据结构作品）
- **入口文件**：`index.html`
- **独立评审数**：1

## 简介

经典 Malkus (1972) 混沌水车三阶常微分系统交互实验室（dω/dt=−νω+b₁, da₁/dt=q₁−Ka₁−ωb₁, db₁/dt=ωa₁−Kb₁），含自适应 (ω,a₁) 相空间缩放渲染及配套 Python Benettin 最大 Lyapunov 指数验证脚本（q₁=240/280/320 实测 λ₁=+0.51237/+0.50140/+0.61579）。

## 迭代与复验记录（V0–V3）

- **V0**：完成立项登记、历史零重叠查重与最小原型骨架。
- **V1**：实现完整功能并执行自动化自测 / 12 种子可复现实验。
- **V2**：完成 1 名独立评审审查并定位边界缺陷。
- **V3**：采纳 Reviewer-A 意见：移除硬编码纵坐标映射，先采样轨线计算 min/max 并按 10% 留白自适应缩放，Node VM 验证全部点严格落在 [60,540]×[46,414] 画布内无底边裁切。

## 权威参照

- [Strogatz, S. H. — Nonlinear Dynamics and Chaos (Ch. 9: The Lorenz Waterwheel)](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
- [MIT OCW — Malkus Waterwheel & Lorenz Equations](https://ocw.mit.edu/)
- [Benettin et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://doi.org/10.1007/BF02128236)
