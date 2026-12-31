# Cross Curve 十字四次代数曲线解析与曲率工作室

- **项目编号**：`cross-curve-quartic-studio--gem60f3--p01`（20261231-gem-60f3 · P01）
- **所属类别**：A · 经典代数/超越曲线交互几何工作室
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否
- **当前状态**：已完成（V3）

## 项目简介

交互式探索十字四次曲线 a²y² + b²x² = x²y²（等价于 a²/x² + b²/y² = 1），实时绘制四支对称分支、渐近线 x=±a 与 y=±b，并同步计算隐式残差、解析曲率 κ 与中心差分数值曲率对照（(1,1,45°) κ=1.50000，(1.4,0.8,35°) κ=1.21298，(0.7,1.5,55°) κ=1.40856）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 944 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、自测/基准脚本与首轮验证。
- **V2（独立评审）**：独立评审员 A 评定 PASS：三组预设曲率与隐式方程残差均经 Node VM 数值核验通过；建议将有限差分步长 h 从 1e-5 调整为 1e-4 以避免二阶差分舍入误差。
- **V3（修复复验）**：已将 `numericCurvature` 中的有限差分步长 `h` 调整为 `1e-4`，提升二阶导数数值精度并复验三组预设曲率与残差一致。

## 复验结果

Node VM 数学公式核验通过：(1,1,45°) κ=1.50000000、(1.4,0.8,35°) κ=1.21297751、(0.7,1.5,55°) κ=1.40856261，隐式残差 < 1e-12。（注：当前沙箱无 Headless Chromium，通过 Node VM 与静态审查完成验证。）

## 权威参照（≥3）

- [MathWorld — Cross Curve (a²/x² + b²/y² = 1)](https://mathworld.wolfram.com/CrossCurve.html)
- [MacTutor History of Mathematics — Famous Curves Index](https://mathshistory.st-andrews.ac.uk/Curves/)
- [Lawrence, J. D. (1972) — A Catalog of Special Plane Curves, Dover](https://store.doverpublications.com/0486602885.html)
