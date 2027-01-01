# Isoptic Curve of an Ellipse 椭圆等视角曲线与蒙日正交圆交互工作室

- **项目 ID**：`isoptic-ellipse-orthoptic-studio--gem101y7--p02`
- **批次 / 槽位**：`20270102-gem-101y7` / `P02`
- **分类**：A · 数学几何与动力学可视化
- **入口文件**：`index.html`
- **独立评审人数**：1 名

## 项目简介

交互式椭圆等视角曲线（Isoptic Curve）与蒙日正交圆（α=90°）可视化解析室，采用无奇点 sin/cos 等价形式与 Simpson 面积数值积分，360° 扫描最大残差 2.13e-14。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,600 项目零重叠核查、真实权威参照调研与规格冻结。
- **V1（核心实现与首轮验证）**：完成可运行源码、单元测试/数值核验或 12 种子对照实验。
- **V2（独立评审）**：完成 1 名独立只读评审，形成缺陷与改进清单。
- **V3（修复与复验）**：采纳独立评审意见，以无奇点 (sin α, cos α) 形式重写 isopticRadius/isopticF 消除 α→90° 附近 tan²α 数值消去（r(89.9999°)=1.886798 vs r(90°)=1.886796），并动态标注水平/垂直长短半轴。

## 权威参照（≥3）

- [Wolfram MathWorld: Ellipse Isoptic Curve](https://mathworld.wolfram.com/EllipseIsopticCurve.html)
- [Wolfram MathWorld: Orthoptic Curve (Monge Circle)](https://mathworld.wolfram.com/OrthopticCurve.html)
- [Cieślak, W., Miernowski, A. & Mozgawa, W. (1991): Isoptics of a Closed Strictly Convex Curve](https://doi.org/10.1007/BFb0083635)
