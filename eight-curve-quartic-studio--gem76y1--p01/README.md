# Eight Curve / Lemniscate of Gerono (8字四次曲线) 交互几何工作室

- **批次与槽位**：`20270101-gem-76y1` / `P01`
- **类别**：A（交互几何与数学可视化）
- **状态**：已完成（V0–V3）
- **独立评审数**：1
## 项目概述

基于 Gerono 双纽线（x = a sin t, y = a sin t cos t；x⁴ = a²(x² - y²)）的交互几何工作室，实时计算解析面积 4a²/3、复合 Simpson 数值积分对比（相对误差 3.42e-13）与曲率梳可视化。

## 验证与复验结果

Node VM 数值验证通过：a=1 时解析面积 4/3 ≈ 1.3333333333333，Simpson 积分相对误差 3.42e-13；独立评审 PASS。

## V3 独立评审修复记录

独立评审确认解析面积、参数方程与曲率公式准确无误，V3 完成元数据归档与回归复验。

## 权威参照（≥3）

- [Lemniscate of Gerono — Wolfram MathWorld](https://mathworld.wolfram.com/EightCurve.html)
- [Eight Curve — MacTutor History of Mathematics (University of St Andrews)](https://mathshistory.st-andrews.ac.uk/Curves/Eight/)
- [Lawrence, J. D. (1972) A Catalog of Special Plane Curves, Dover](https://archive.org/details/catalogofspecial0000lawr)
