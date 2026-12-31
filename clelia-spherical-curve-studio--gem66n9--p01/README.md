# Clelia 克莱利亚球面曲线交互与 Frenet 曲率挠率分析工作室

- **项目编号**：`P01` (`clelia-spherical-curve-studio--gem66n9--p01`)
- **所属批次**：`20261231-gem-66n9`
- **分类**：A · 经典数学曲线、微分几何与空间动力学可视化
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

纯前端零依赖交互式 Clelia 球面曲线（φ=mθ, x=R cos(mθ)cosθ, y=R cos(mθ)sinθ, z=R sin(mθ)）3D 投影工作室，支持实时调节球半径 R、频率比 m 与观察方位角，内置 Simpson 与梯形弧长数值积分、球面残差校验及 Frenet 曲率 κ 与挠率 τ 实时计算。

## 迭代与独立评审记录

- **V0**：完成历史 1,040 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/验证脚本或 12 种子多基线实验。
- **V2**：独立评审员 A 评 PASS_WITH_MINOR_FIXES：核验 cleliaPoint、cleliaSpeed、Simpson 弧长与球面残差数学准确，指出 frenetKappaTau() 中三阶中心差分步长 h=1e-4 易产生浮点抵消噪声。
- **V3**：将 frenetKappaTau() 差分步长调整为 h=2e-3 以抑制三阶有限差分浮点抵消噪声，完成数学公式与边界复验。

## 权威参照（≥3）

- [MathWorld — Clelia Curve (Weisstein, E. W.)](https://mathworld.wolfram.com/CleliaCurve.html)
- [MacTutor History of Mathematics — Luigi Guido Grandi & Spherical Curves](https://mathshistory.st-andrews.ac.uk/Curves/Clelia/)
- [do Carmo, M. P. (1976) — Differential Geometry of Curves and Surfaces, Prentice-Hall](https://archive.org/details/differentialgeom00doca)
