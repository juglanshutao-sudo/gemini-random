# Cartesian Oval 笛卡尔卵形光学折射四次曲线工作室

- **项目编号**：`cartesian-oval-optics-quartic-studio--gem57c9--p02`（批次 `20261231-gem-57c9` · 槽位 `P02`）
- **分类**：A · 交互式数学曲线与低维混沌动力系统工作室
- **阶段与状态**：`V3` · 已完成
- **独立评审**：1 名独立只读子智能体评审完成

## 简介

交互式笛卡尔卵形双焦点光学折射工作室，求解 r₁ ± m·r₂ = a 对应的内外双卵/单支四次曲线，实时检验双焦点光程残差（≤ 6.44e-15）与四次代数方程残差（≤ 4.55e-12），并动态区分双支与单支（a < m·c）拓扑。

## 核心说明与复现

- 数学定义：`r₁ ± m·r₂ = a`，焦点 `F₁(-c, 0)`、`F₂(c, 0)`，满足斯涅尔折射光程不变条件。
- 数值校验：双焦点光程残差 `≤ 6.44e-15`，四次多项式隐式残差 `≤ 4.55e-12`；当 `a < m·c`（如 `a=1.2, m=0.90, c=1.4`）时自动识别单支（360 点）。
- 使用方式：浏览器打开 `index.html`，调节 `a`、`m`、`c` 观察折射卵形演变。

## 迭代记录（V0 → V3）

- **V0**：完成历史 896 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：完成 1 名独立只读评审员审阅。
- **V3**：采纳独立评审员 A 建议：将状态栏扫描点数分支标签改为按实际有效点数动态区分“内卵+外卵双支”与“单支卵形”（避免 a=1.2, m=0.90, c=1.4 单支工况误标双支），并通过 Node JS 语法复验。

## 参考资料

- [Wolfram MathWorld — Cartesian Ovals](https://mathworld.wolfram.com/CartesianOvals.html)
- [MacTutor History of Mathematics — Cartesian Oval](https://mathshistory.st-andrews.ac.uk/Curves/Cartesian/)
- [MathCurve — Cartesian Oval (Ovale de Descartes)](https://mathcurve.com/courbes2d.gb/descartes/descartes.shtml)
