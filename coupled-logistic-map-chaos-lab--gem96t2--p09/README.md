# Coupled Logistic Map (Kaneko 1984) 耦合混沌映射与 Lyapunov 谱实验室

- **项目编号**：`coupled-logistic-map-chaos-lab--gem96t2--p09`
- **所属批次**：`20270101-gem-96t2` (`gem96t2` · `P09`)
- **类别**：`A` — 经典几何曲线与混沌动力学交互实验室
- **入口文件**：`index.html`
- **阶段与状态**：`V3` · `已完成`
- **独立评审人数**：`1` 名

## 项目概述

基于 Kaneko (1984) 耦合逻辑斯谛映射格子的二维非线性动力学交互实验室：实时绘制相空间吸引子并用 2×2 QR Gram-Schmidt 正交化计算完整双 Lyapunov 指数谱 (λ₁, λ₂)，清晰区分周期/同步态、单正指数混沌态与双正指数超混沌态（默认超混沌参数 r=3.96, ε=0.08，λ₁=+0.41350, λ₂=+0.32374）。

## V0–V3 迭代记录

- **V0**：完成全历史 1,520 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验并生成初始图表。
- **V2**：组织 3 名独立只读子智能体评审，逐行核查算法保真度、安全边界与实验统计严谨性。
- **V3**：响应独立评审 Reviewer-A（REVISE_REQUIRED）：将初始页面默认参数从周期同步态 (r=3.92, ε=0.12) 修正为经 2×2 QR 校验的超混沌态 (r=3.96, ε=0.08)，并在 verify_coupled_logistic.py 中新增 λ₂>0.10 超混沌断言，3 组基准点复验全通过。

## 真实权威参照

- [K. Kaneko (1984), Period-Doubling of Kink-Antikink Patterns, Quasiperiodicity in Antiferro-Like Structures and Spatial Intermittency in Coupled Logistic Lattice](https://academic.oup.com/ptp/article/72/3/480/1865384)
- [G. Benettin et al. (1980), Lyapunov Characteristic Exponents for Smooth Dynamical Systems (Meccanica)](https://link.springer.com/article/10.1007/BF02128236)
- [Scholarpedia: Coupled Map Lattice](http://www.scholarpedia.org/article/Coupled_map_lattice)
