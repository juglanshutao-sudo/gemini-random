# Oval of Descartes 笛卡尔卵形双极光学曲线工作室

- **项目 ID**：`oval-of-descartes-bipolar-studio--gem107e4--p02`
- **批次 / 槽位**：`20270102-gem-107e4` / `P02`
- **类别**：`A`（数学几何与动力学可视化）
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

双极光学方程 r₁+m·r₂=a 的解析极坐标求解与斯涅尔折射定律实时验证工作室，支持玻璃/水/椭圆退化预设，实时输出双极残差与 sinθ₁/sinθ₂=m 光学精度验证。

## 迭代记录（V0–V3）

- **V0**：完成全历史 1,696 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并通过初始单元测试/实验运行。
- **V2**：完成 1 名独立只读子智能体深度评审。
- **V3**：应用 Reviewer-A 修复：为 `snellRatioAt` 增加焦点与零梯度除零保护（返回 NaN），画布直接标注焦点 F₁/F₂ 并实时展示当前方向卵形支数。

## 权威参照（References）

- [Wolfram MathWorld: Cartesian Ovals](https://mathworld.wolfram.com/CartesianOvals.html)
- [MacTutor History of Mathematics: Cartesian Oval](https://mathshistory.st-andrews.ac.uk/Curves/Cartesian/)
- [Wikipedia: Cartesian oval](https://en.wikipedia.org/wiki/Cartesian_oval)
