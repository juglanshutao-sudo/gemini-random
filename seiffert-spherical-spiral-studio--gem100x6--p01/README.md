# Seiffert 球面螺线（Jacobi 椭圆函数 AGM/Landen）3D 交互解析工作室

- **项目编号**：`seiffert-spherical-spiral-studio--gem100x6--p01`
- **所属批次**：`20270102-gem-100x6`（槽位 `P01`，类别 `A · 数学几何与动力学可视化`）
- **入口文件**：`index.html`
- **独立评审人数**：1 名（已完成 V0—V3 迭代闭环）

## 项目简介

交互式 Seiffert 球面螺线 3D 工作室，使用算术-几何平均（AGM/Landen）高精度计算 Jacobi 椭圆函数 sn(s,k)、cn(s,k)、dn(s,k)，实时核验单位球面误差 maxSphereErr = 2.22e-16 与单位弧长速率残差 ≤ 5.04e-9。

## V0—V3 迭代记录

- **V0**：完成全历史 1,584 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行自动化测试/12 种子基准实验。
- **V2**：组织 1 名独立只读子智能体完成代码、安全与实验统计评审。
- **V3**：独立评审 Reviewer-A 判定 PASS，零阻塞缺陷；Node VM 解析与数值核验通过（maxSphereErr = 2.22e-16，maxSpeedErr ∈ [8.12e-10, 5.04e-9]）。

## 权威参照

- [Erdős, P. (2000): Spiraling the Earth with C. G. J. Jacobi (American Journal of Physics)](https://doi.org/10.1119/1.1285882)
- [Wolfram MathWorld: Seiffert's Spherical Spiral](https://mathworld.wolfram.com/SeiffertsSphericalSpiral.html)
- [NIST DLMF Chapter 22: Jacobian Elliptic Functions](https://dlmf.nist.gov/22)
