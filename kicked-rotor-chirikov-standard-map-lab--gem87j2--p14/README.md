# P14 — 受击转子与 Chirikov 标准映射 (Standard Map) KAM 环面破裂实验室

- **项目 ID**: `kicked-rotor-chirikov-standard-map-lab--gem87j2--p14`
- **批次**: `20270101-gem-87j2` | **分类**: `A` (交互几何与动力系统可视化实验室) | **状态**: `已完成 (V3)`
- **入口文件**: `index.html` | **独立评审**: `1 名`

## 概述

纯本地 HTML5 Canvas 哈密顿保守混沌交互实验室，实时演化 Chirikov 标准映射 (p_{n+1}=p_n+K·sin(θ_n), θ_{n+1}=θ_n+p_{n+1})，直观展示 K 从 0.5 增至黄金 KAM 环面临界值 K_c≈0.971635 再到全局混沌海的相空间演化，配套 verify_standard_map.py 核验保面积雅可比行列式 |det(J)-1| ≤ 4.44e-16 与最大李雅普诺夫指数。

## 验证与 V3 迭代记录

- **实测验证**: verify_standard_map.py 实测 K=0.5000(λ₁=+0.00043), K=0.9716(λ₁=+0.00035), K=2.5000(λ₁=+0.52017), K=5.0000(λ₁=+0.97043), max|det(J)-1|<=4.44e-16。
- **V3 修复与复验**: 经独立评审运行 verify_standard_map.py 核验保面积辛结构与不同 K 值下李雅普诺夫指数准确无误（Pass）。

## 参考来源

- [Chirikov, B. V. (1979) — A Universal Instability of Many-Dimensional Oscillator Systems, Physics Reports 52(5): 263-379](https://doi.org/10.1016/0370-1573(79)90023-1)
- [Greene, J. M. (1979) — A Method for Determining a Stochastic Transition, J. Math. Phys. 20(6): 1183-1201](https://doi.org/10.1063/1.524170)
- [Scholarpedia — Chirikov Standard Map (by Boris Chirikov & Dima Shepelyansky)](http://www.scholarpedia.org/article/Chirikov_standard_map)
