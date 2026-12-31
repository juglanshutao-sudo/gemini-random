# Zhou-Chen (2004) 统一混沌系统相空间与 Lyapunov 实验室

- **项目编号**：`zhou-chen-2004-unified-chaos-lab--gem54z6--p09`
- **所属批次**：`20261231-gem-54z6`（槽位 `P09`）
- **分类**：A · 经典几何曲线与非线性混沌动力系统交互实验室
- **当前阶段**：`V3`（已完成）
- **独立评审份数**：`1`
- **入口文件**：`index.html`

## 项目简介

Zhou-Chen (2004) 三维双翼混沌系统（x'=a(y-x), y'=cx-xz, z'=xy-bz）3D 投影交互实验室，配套耦合变分 RK4 最大 Lyapunov 指数验证器 verify_zhou_chen.py（解析 Jacobian 差分误差 ≤3.37e-9）。

## 验证与复测结果

- verify_zhou_chen.py 实测：c=16.0/18.0/20.0 对应 λ1 = +0.03824 / +0.75336 / +0.78696，maxR = 24.05 / 34.49 / 37.65。

## 迭代与评审修复记录

- **V0**：完成历史 848 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能/算法实现、自测与基准实验。
- **V2**：组织 1 名独立只读评审员进行源码、边界与统计审计。
- **V3**：独立评审员 A 核验前后端 ODE 方程、平衡点公式与解析 Jacobian（中心差分误差 ≤3.37e-9）全部 PASS。

## 权威参照

- [Zhou, T., Chen, G., & Yang, Q. (2004) — Constructing a New Chaotic System Based on the Shilnikov Criterion, Chaos, Solitons & Fractals 19(4)](https://doi.org/10.1016/S0960-0779(03)00250-9)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica 15](https://doi.org/10.1007/BF02128236)
- [Sprott, J. C. — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/chaos/)
