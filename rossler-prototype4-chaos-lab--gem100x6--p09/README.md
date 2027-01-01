# Rössler Prototype-4 三维混沌吸引子与 Benettin 最大 Lyapunov 指数实验室

- **项目编号**：`rossler-prototype4-chaos-lab--gem100x6--p09`
- **所属批次**：`20270102-gem-100x6`（槽位 `P09`，类别 `A · 数学几何与动力学可视化`）
- **入口文件**：`index.html`
- **独立评审人数**：1 名（已完成 V0—V3 迭代闭环）

## 项目简介

交互式 Rössler Prototype-4 混沌系统 3D 相空间实验室，采用 RK4 积分与 Benettin 正交重标定法实时估计最大 Lyapunov 指数 λ₁（a=0.44/0.48/0.50 时分别为 +0.077/+0.038/+0.086，轨迹有界 maxR ≤ 2.97）。

## V0—V3 迭代记录

- **V0**：完成全历史 1,584 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行自动化测试/12 种子基准实验。
- **V2**：组织 1 名独立只读子智能体完成代码、安全与实验统计评审。
- **V3**：应用 Reviewer-A（PASS_WITH_FIXES）修复：将预设下拉框中的 λ₁ 标签与实时 RK4/Benettin 数值输出严格同步（+0.077 / +0.038 / +0.086），Node VM 复验通过。

## 权威参照

- [Rössler, O. E. (1979): An Equation for Hyperchaos / Continuous Chaos (Physics Letters A)](https://doi.org/10.1016/0375-9601(79)90150-6)
- [Sprott, J. C. (2010): Elegant Chaos — Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/eligchaos.htm)
- [Benettin, G. et al. (1980): Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://doi.org/10.1007/BF02128236)
