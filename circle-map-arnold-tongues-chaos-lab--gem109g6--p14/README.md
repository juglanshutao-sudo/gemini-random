# Sine-Circle Map 正弦圆映射与 Arnold 舌锁模混沌交互实验室

- **项目 ID**: `circle-map-arnold-tongues-chaos-lab--gem109g6--p14`
- **批次 / 槽位**: `20270102-gem-109g6` / `P14`
- **类别**: `A` (数学几何与动力学可视化)
- **入口文件**: `index.html`
- **独立评审人数**: `1`
- **当前阶段**: `V3 (已完成)`

## 项目概述

交互探索一维正弦圆映射 θ_{n+1} = θ_n + Ω − (K/2π)sin(2πθ_n) mod 1 的返回映射与轨道动力学，实时计算卷绕数 W 与李雅普诺夫指数 λ，覆盖锁模 Arnold 舌（K<1）、黄金比例临界点（K=1）与超临界混沌（K>1），附 Python 离线校验脚本。

## V0—V3 迭代记录

- **V0**: 完成全历史 1,728 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**: 实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**: 组织 1 名独立只读子智能体评审，逐行核查算法保真度、安全边界与统计严谨性。
- **V3**: 应用独立评审修复：在返回映射跨越 mod-1 折返间断点时自动断开 ctx.moveTo 消除竖直伪连线；将混沌判定阈值下调至 0.005 并细化「Critical (K=1, Ω=φ⁻¹)」状态标签。

## 权威参照

- [V. I. Arnold (1961): Small Denominators I — Mapping the Circle onto Itself](https://en.wikipedia.org/wiki/Arnold_tongue)
- [Jensen, Bak & Bohr (1984): Transition to Chaos by Interaction of Resonances in Dissipative Systems (Phys. Rev. A)](https://doi.org/10.1103/PhysRevA.30.1960)
- [Strogatz (2015): Nonlinear Dynamics and Chaos, 2nd Edition](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
