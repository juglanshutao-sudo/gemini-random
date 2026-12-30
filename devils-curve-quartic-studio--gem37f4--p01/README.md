# Devil's Curve 恶魔四次曲线（极坐标与双纽环）工作室

- **项目 ID**：`devils-curve-quartic-studio--gem37f4--p01`
- **所属批次**：`20261231-gem-37f4`（槽位 `P01`，类别 `A` — 交互数学曲线与混沌动力学可视化）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`index.html`
- **独立评审**：1 名独立只读评审员

## 项目简介
交互式探索四次代数曲线 y²(y²−a²)=x²(x²−b²)，支持极坐标方程 r²(θ)=(a²sin²θ−b²cos²θ)/(sin²θ−cos²θ)、临界角 θ_c=atan(b/a)、渐近线 y=±x 与 a=b 退化态实时观测。

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 1 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：V2 独立评审发现 index.html 第 91 行中央哑铃双纽环在 b>a 与 a>b 下的方向标签颠倒；V3 已修正为 b>a 对应垂直哑铃双纽环、a>b 对应水平哑铃双纽环，并通过 Node vm.Script 语法校验。

## 权威参照
- [Wolfram MathWorld — Devil's Curve](https://mathworld.wolfram.com/DevilsCurve.html)
- [MacTutor History of Mathematics — Devil's Curve](https://mathshistory.st-andrews.ac.uk/Curves/Devils/)
- [Wikipedia — Devil's curve](https://en.wikipedia.org/wiki/Devil%27s_curve)
