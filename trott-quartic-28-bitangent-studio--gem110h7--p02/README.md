# Trott 四次曲线与实双切线交互探索工作室

- **项目 ID**: `trott-quartic-28-bitangent-studio--gem110h7--p02`
- **批次**: `20270102-gem-110h7`（槽位 `P02`，类别 `A · 数学几何与动力学可视化`）
- **入口文件**: `index.html`
- **探索研发项目**: 否
- **真实需求证据**: 否
- **独立评审人数**: 1 名独立只读子智能体

## 项目概述

用 Marching Squares 等值线实时渲染 Trott 经典四次曲线 144(x⁴+y⁴)−225(x²+y²)+350x²y²+81=0（Plücker 28 条全实双切线范例），精确解析求解并叠加 8 条轴平行实双切线（x,y = ±0.444564 与 ±0.712525）及 16 个切点（max|F(x,y)| = 1.42e-14）。

## V0–V3 迭代与独立评审修复记录

- **V0**: 完成全历史 1,744 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**: 完成核心代码、自动化自测/求解器或 12 种子对照实验与图表。
- **V2**: 经 1 名独立只读子智能体代码与统计/视觉审查。
- **V3**: 根据独立评审意见，移除占位包络框 bVal=1.0785 及调试注释，由判别式 39556x⁴−27900x²+3969=0 解析导出 8 条精确轴平行实双切线与 16 个金色切点，Node VM 复验 max|F(x,y)| = 1.42e-14。

## 权威参照（≥3）

- [Trott (1997): Applying GroebnerBasis to Three Problems in Geometry (Mathematica in Education and Research)](https://en.wikipedia.org/wiki/Trott_curve)
- [Wolfram MathWorld: Trott Curve](https://mathworld.wolfram.com/TrottCurve.html)
- [Wikipedia: Bitangents of a quartic (Plücker's 28 bitangents)](https://en.wikipedia.org/wiki/Bitangents_of_a_quartic)
