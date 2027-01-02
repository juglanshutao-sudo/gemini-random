# Kapitza (1951) 高频垂直受迫倒立摆动态稳定化实验室

- **项目 ID**: `kapitza-pendulum-1951-inverted-stability-lab--gem110h7--p14`
- **批次**: `20270102-gem-110h7`（槽位 `P14`，类别 `A · 数学几何与动力学可视化`）
- **入口文件**: `index.html`
- **探索研发项目**: 否
- **真实需求证据**: 否
- **独立评审人数**: 1 名独立只读子智能体

## 项目概述

基于 RK4 (dt=0.001, T=12.0s) 交互式求解 Kapitza 高频垂直受迫倒立摆方程 φ''+γφ'−(g/L+(Aω²/L)cos(ωt))sin(φ)=0，在线验证稳定判据 Aω > √(2gL) ≈ 4.429 m/s；Python 校验器实测 Aω=2.50 坠落（末段 max|φ|=3.7143），Aω=6.00（0.0566）与 Aω=9.60（0.0641）均实现倒立动态稳定。

## V0–V3 迭代与独立评审修复记录

- **V0**: 完成全历史 1,744 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**: 完成核心代码、自动化自测/求解器或 12 种子对照实验与图表。
- **V2**: 经 1 名独立只读子智能体代码与统计/视觉审查。
- **V3**: 根据独立评审修复：将 HTML 前端 RK4 积分参数从 dt=0.002/8s 精确对齐至 verify_kapitza.py 的 dt=0.001/12.0s（12,000 步，末段 t∈[8,12]s），并补充 φ/t 坐标轴、±π 刻度与 ±3.5 rad 裁剪说明。

## 权威参照（≥3）

- [Kapitza (1951): Dynamic stability of a pendulum when its point of suspension vibrates (Soviet Physics JETP)](https://en.wikipedia.org/wiki/Kapitza%27s_pendulum)
- [Landau & Lifshitz: Mechanics (Vol. 1, §30 Motion in a rapidly oscillating field)](https://en.wikipedia.org/wiki/Course_of_Theoretical_Physics)
- [Butikov (2001): On the dynamic stabilization of an inverted pendulum (American Journal of Physics)](https://doi.org/10.1119/1.1365403)
