# Ampère's Curve 安培四次曲线交互工作室

- **项目 ID**：`ampere-quartic-curve-studio--gem55a7--p01`
- **批次号**：`20261231-gem-55a7`（槽位 `P01`）
- **分类**：A · 数学几何与非线性动力系统交互实验室
- **入口文件**：`index.html`
- **状态**：已完成（V3，独立评审 1 份）

## 项目摘要

基于隐式四次方程 (y²−x²)(x−a)(2x−3a)=4(x²+y²−2ax)² 构建的纯前端安培四次曲线实验室，通过 u=y² 解析二次求根精确绘制全部实分支，支持尺度参数 a、横坐标探针、3 个精确二重点 (0,0) 与 (a,±a) 标注及隐式曲率/残差实时计算（实测最大隐式残差 ≤ 5.995×10⁻¹⁵）。

## V0–V3 迭代记录

- **V0**：完成历史 864 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 1 名独立只读评审员代码与结果审查。
- **V3**：采纳独立评审员 A 意见：修正第 52 行注释明确隐式曲率采用中心有限差分 (h=1e-5)，清理未完成注释并在画布上以金色圆点精确标注 3 个二重点 (0,0)、(a,a)、(a,-a)，Node VM 复验残差 2.22×10⁻¹⁵。

## 权威参照（≥ 3 项）

- [MacTutor History of Mathematics — Ampère's Curve](https://mathshistory.st-andrews.ac.uk/Curves/Amperes/)
- [Wolfram MathWorld — Ampère's Curve](https://mathworld.wolfram.com/AmperesCurve.html)
- [Ferréol, R. — Encyclopédie des formes mathématiques remarquables: Courbe d'Ampère](https://mathcurve.com/courbes2d.gb/ampere/ampere.shtml)
