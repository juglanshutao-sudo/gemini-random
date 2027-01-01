# Knot Curve 纽结四次曲线隐式解析与曲率交互工作室

- **项目 ID**：`knot-curve-quartic-studio--gem101y7--p01`
- **批次 / 槽位**：`20270102-gem-101y7` / `P01`
- **分类**：A · 数学几何与动力学可视化
- **入口文件**：`index.html`
- **独立评审人数**：1 名

## 项目简介

交互式 Knot Curve 四次隐式曲线工作室，解析求解 (x²−a²)² = a·y²·(3a+2y) 正负双支、自交二重点 (0,−a) 与隐式解析曲率，798 点全分支扫描最大残差 8.88e-16。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,600 项目零重叠核查、真实权威参照调研与规格冻结。
- **V1（核心实现与首轮验证）**：完成可运行源码、单元测试/数值核验或 12 种子对照实验。
- **V2（独立评审）**：完成 1 名独立只读评审，形成缺陷与改进清单。
- **V3（修复与复验）**：综合独立评审修复解析曲率完整隐式项与奇点 NaN 保护（在 (0,-a) 显示“奇点(无定义)”），并将残差扫描覆盖完整 [-1.5a, 0.5a] 端点与 ±x 双支（798 点，maxR=8.88e-16）。

## 权威参照（≥3）

- [Wolfram MathWorld: Knot Curve](https://mathworld.wolfram.com/KnotCurve.html)
- [MacTutor History of Mathematics: Famous Curves Index](https://mathshistory.st-andrews.ac.uk/Curves/)
- [Lawrence, J. D. (1972): A Catalog of Special Plane Curves (Dover)](https://store.doverpublications.com/products/9780486602882)
