# Kulp Quartic 尖顶四次曲线交互与微分几何分析工作室

- **项目编号**：`kulp-quartic-curve-studio--gem65m8--p01`
- **所属批次**：`20261231-gem-65m8`（槽位 `P01`）
- **类别**：A · 数学曲线、几何可视化与非线性动力系统交互工作室
- **入口文件**：`index.html`
- **独立评审数**：1

## 项目简介

基于 Canvas 2D 的 Kulp Quartic 四次曲线 (x²+a²)y² = a²b² 交互可视化工作室，实时计算上下两支显式坐标、渐近线 y=0、拐点 x=±a/√3、解析曲率 κ(x) 与有限区间包络面积 4ab·asinh(X/a)，残差实测 ≤ 2.22e-16、解析与中心差分曲率误差 ≤ 1.35e-6。

## 实测验证结果

隐式方程残差 ≤ 2.22e-16；解析 vs 中心差分曲率最大误差 ≤ 1.35e-6；区间包络面积公式 4ab·asinh(X/a) 精确对齐。

## V0—V3 迭代记录

- **V0**：完成历史 1,024 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：核验显式解 y=±ab/√(x²+a²) 代入方程残差 ≤ 2.22e-16，解析曲率公式与中心差分误差 ≤ 1.35e-6，包络面积 4ab·asinh(X/a) 与数值积分吻合，交互控件响应与白底高对比排版清晰。
- **V3**：保留核心解析引擎并通过最终合规与端到端校验，确认零依赖离线单页正常运行。

## 参考资料

- [MathWorld — Kulp Quartic](https://mathworld.wolfram.com/KulpQuartic.html)
- [MacTutor History of Mathematics — Famous Curves Index](https://mathshistory.st-andrews.ac.uk/Curves/)
- [Lawrence, J. D. (1972) — A Catalog of Special Plane Curves, Dover Publications](https://archive.org/details/catalogofspecial0000lawr)
