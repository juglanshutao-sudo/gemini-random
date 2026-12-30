# Cruciform 十字四次曲线（x²y²−a²x²−b²y²=0）工作室

- **项目 ID**：`cruciform-quartic-curve-studio--gem38g5--p02`
- **所属批次**：`20261231-gem-38g5`（槽位 `P02`，类别 `A` — 交互数学曲线与混沌动力学可视化）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`index.html`
- **独立评审**：1 名独立只读评审员

## 项目简介
参数化可视化十字四次曲线 (b·sec t, a·csc t) 及其渐近线 x=±b, y=±a，展示中心禁区矩形面积 4ab 与分支距原点精确最近距离 r_min=a+b。

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 1 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：V2 独立评审发现最近距离误用了星形线公式 (a^(2/3)+b^(2/3))^(3/2)（MAJOR）；V3 已修正为精确解析解 r_min = a + b（x=√(b(a+b)), y=√(a(a+b))）并通过 Node vm.Script 复验。

## 权威参照
- [Wolfram MathWorld — Cruciform Curve](https://mathworld.wolfram.com/Cruciform.html)
- [Mathcurve — Courbe cruciforme](https://mathcurve.com/courbes2d.gb/cruciforme/cruciforme.shtml)
- [Wikipedia — Cruciform curve](https://en.wikipedia.org/wiki/Cruciform_curve)
