# Evans-Fung (1972) 双凹圆盘红细胞曲线交互工作室

- **项目 ID**：`biconcave-disc-rbc-curve-studio--gem107e4--p01`
- **批次 / 槽位**：`20270102-gem-107e4` / `P01`
- **类别**：`A`（数学几何与动力学可视化）
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

基于 Evans & Fung (1972) 红细胞生物力学截面方程 y(x)=±(R/2)√(1-u²)(c₀+c₁u²+c₂u⁴) 的交互几何工作室，内置 Beta 积分解析面积/旋转体体积与三角代换 Simpson 数值验证（误差 <1e-12），并具备自交警报与自适应视口缩放。

## 迭代记录（V0–V3）

- **V0**：完成全历史 1,696 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并通过初始单元测试/实验运行。
- **V2**：完成 1 名独立只读子智能体深度评审。
- **V3**：应用 Reviewer-A 修复：新增多项式取负非物理自交实时警告、自适应画布缩放（消除 R=5.0/c₁=2.60 纵向溢出）、一键重置按钮与滑块 aria-label 无障碍标注。

## 权威参照（References）

- [Evans & Fung (1972): Improved measurements of the erythrocyte geometry (Microvascular Research)](https://doi.org/10.1016/0026-2862(72)90069-6)
- [Wikipedia: Red blood cell — Biconcave shape](https://en.wikipedia.org/wiki/Red_blood_cell)
- [Wolfram MathWorld: Beta Function](https://mathworld.wolfram.com/BetaFunction.html)
