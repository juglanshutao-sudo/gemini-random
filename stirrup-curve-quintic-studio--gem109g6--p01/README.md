# Stirrup Curve 马镫五次代数曲线解析几何交互工作室

- **项目 ID**: `stirrup-curve-quintic-studio--gem109g6--p01`
- **批次 / 槽位**: `20270102-gem-109g6` / `P01`
- **类别**: `A` (数学几何与动力学可视化)
- **入口文件**: `index.html`
- **独立评审人数**: `1`
- **当前阶段**: `V3 (已完成)`

## 项目概述

互动探索经典五次代数曲线 Stirrup Curve（无量纲方程 (X²−1)² = Y²(Y−1)(Y−2)(Y+5)）：实时解析求解双正实支、标记二重点 (±a, 0)、计算隐式有限差分曲率与全曲线残差扫描（<1e-12）。

## V0—V3 迭代记录

- **V0**: 完成全历史 1,728 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**: 实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**: 组织 1 名独立只读子智能体评审，逐行核查算法保真度、安全边界与统计严谨性。
- **V3**: 应用独立评审修复：将画布缩放升级为随尺度参数 a 动态适配（覆盖 a≤1.6 无裁切）；在二重点 (±a, 0) 处使 implicitCurvature 返回 null 并明确显示「奇点 (二重点)」而非误报 0。

## 权威参照

- [MacTutor History of Mathematics: Stirrup Curve](https://mathshistory.st-andrews.ac.uk/Curves/Stirrup/)
- [Wolfram MathWorld: Stirrup Curve](https://mathworld.wolfram.com/StirrupCurve.html)
- [Wikipedia: Algebraic Curve](https://en.wikipedia.org/wiki/Algebraic_curve)
