# T-System (Tigan 2008) 三维混沌吸引子与最大李雅普诺夫指数实验室

- **项目编号**: `t-system-2008-chaos-lab--gem105c2--p09`
- **批次**: `20270102-gem-105c2`（槽位 `P09`）
- **分类**: E · 动力系统混沌与物理仿真
- **入口文件**: `index.html`
- **当前阶段**: V3（已完成，独立评审 1 名）

## 项目简介

基于 RK4 积分与 Benettin 重正化算法实现 Tigan 2008 三维混沌 T-System（dx=a(y-x), dy=(c-a)x-axz, dz=xy-bz），实时展示三维相空间投影、散度 -(a+b)、平衡点 z*=(c-a)/a 与最大李雅普诺夫指数 λ₁。

## V0—V3 迭代记录

1. **V0**: 完成全历史 1,664 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2**: 独立评审 A（PASS）：verify_tsystem.py 通过，微分方程、散度 -(a+b) 与平衡点 z*=(c-a)/a 数学准确，DOM 输出安全。
4. **V3**: 评审通过，复跑 verify_tsystem.py 确认 λ₁ > 0 与相空间有界性。

## 权威参照（≥ 3 项）

- [Tigan, G. & Opris, D. (2008) — Analysis of a 3D Chaotic System (Chaos, Solitons & Fractals)](https://doi.org/10.1016/j.chaos.2006.07.052)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://doi.org/10.1007/BF02128236)
- [Scholarpedia — Lyapunov Exponent](http://www.scholarpedia.org/article/Lyapunov_exponent)
