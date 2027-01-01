# 塞瓦摆线六次代数曲线 (Cycloid of Ceva) 极坐标与曲率交互工作室

- **项目编号**：`cycloid-of-ceva-sextic-studio--gem91n6--p01`（批次 `20270101-gem-91n6` · 槽位 `P01`）
- **分类**：`A` — 数学/几何/物理交互工作室
- **迭代状态**：`V3` 已完成（独立评审数：`1`）

## 简介与核心结果

交互式探索三等分角经典六次代数曲线塞瓦摆线 (x²+y²)³ = a²(3x²-y²)²（极坐标 r = a(1 + 2cos2θ)），实时核验隐式残差（a=1.3 时最大残差 1.82e-12）、解析曲率 κ(θ) 与 Simpson 极坐标面积（15.927875 vs 解析值 3πa²，相对误差 7.81e-16）。

## 快速运行

- 入口文件：`index.html`
- 运行方式：在浏览器打开 `index.html`

## V0–V3 迭代与独立评审修复

- **V0**：完成历史批次去重登记与权威参照调研。
- **V1**：完成核心功能实现、单元测试/验证器/12 种子基准实验。
- **V2**：由 1 名独立只读子智能体执行代码与实验审查。
- **V3**：根据独立评审将画布缩放改为随尺度参数 a 动态适配（Math.min(82, ...)），消除高参数 a=1.6 时曲线边界裁切。

## 权威参照（References）

- [MathWorld — Cycloid of Ceva](https://mathworld.wolfram.com/CycloidofCeva.html)
- [Mathcurve — Cycloïde de Ceva](https://mathcurve.com/courbes2d.gb/ceva/ceva.shtml)
- [J. D. Lawrence, A Catalog of Special Plane Curves (Dover, 1972)](https://archive.org/details/catalogofspecial0000lawr)
