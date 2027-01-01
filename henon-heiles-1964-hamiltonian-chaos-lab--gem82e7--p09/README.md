# Hénon-Heiles (1964) 哈密顿混沌与庞加莱截面实验室

- **项目编号**：`henon-heiles-1964-hamiltonian-chaos-lab--gem82e7--p09`
- **所属批次**：`20270101-gem-82e7`（槽位 `P09`，类别 `A`）
- **入口文件**：`index.html / verify_henon_heiles.py`
- **独立评审人数**：1

## 简介

交互式 Hénon-Heiles 1964 星系势场哈密顿系统四阶辛积分器（Yoshida 4th-order）与庞加莱截面（x=0, pₓ>0）实验室，联动展示 E=1/12（准周期 KAM 环面）、E=1/8（混合相空间）至 E=1/6（全域混沌）的能量守恒（max|ΔH| ≤ 8.27e-9）与最大李雅普诺夫指数（λ₁=+0.00728 / +0.06449 / +0.11182）。

## 迭代与独立评审复验（V0–V3）

- **V0**：完成立项登记、文献/需求对照与原型骨架搭建。
- **V1**：完成核心实现与首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审员代码与实验审查。
- **V3**：Reviewer-A 建议在前端辛积分循环中增加逃逸势阱防护（防止 E>1/6 发散导致 NaN）→ V3 已在 integrateOrbit 中加入 r²>25 与 Number.isFinite 终止保护，Node VM 复验 E=0.30 安全中止且无 NaN。

## 参考资料

- [Hénon & Heiles (1964) — The Applicability of the Third Integral of Motion (AJ 69, 73)](https://ui.adsabs.harvard.edu/abs/1964AJ.....69...73H/abstract)
- [Yoshida (1990) — Construction of Higher Order Symplectic Integrators (Phys. Lett. A)](https://www.sciencedirect.com/science/article/abs/pii/0375960190900923)
- [Scholarpedia — Hénon-Heiles System](http://www.scholarpedia.org/article/Henon-Heiles_system)
