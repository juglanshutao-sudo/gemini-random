# 双叶线四次代数曲线 (Double Folium) 极坐标与曲率交互工作室

- **项目编号**：`double-folium-quartic-curve-studio--gem90m5--p01`（批次 `20270101-gem-90m5` · 槽位 `P01`）
- **分类**：A · 数学/几何/物理交互工作室
- **配额标签**：常规工程/研究项目
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审 1 次）

## 简介

交互式探索四次代数曲线双叶线 (x²+y²)² = 4axy²（极坐标 r = 4a cosθ sin²θ），实时计算解析曲率 κ(θ)、隐式方程残差 |F| 与 Simpson 数值面积（解析值 ½πa²）。

## 迭代与独立评审修复（V0 → V3）

- **V0**：去重立项、收集 ≥3 个真实权威参照并确定验证指标。
- **V1**：实现完整程序/实验脚本并运行初始测试与基准采集。
- **V2**：完成 1 份独立评审核查。
- **V3**：根据独立评审修复尖点处曲率返回 0 的数学失真（改为返回 Infinity 并显示「发散/未定义 (尖点)」），并将画布缩放改为随尺度参数 a 动态适配，消除 a=1.6 时曲线裁切。

## 权威参照

- [MathWorld — Double Folium](https://mathworld.wolfram.com/DoubleFolium.html)
- [MacTutor History of Mathematics — Double Folium](https://mathshistory.st-andrews.ac.uk/Curves/Double/)
- [J. D. Lawrence, A Catalog of Special Plane Curves (Dover, 1972)](https://archive.org/details/catalogofspecial0000lawr)
