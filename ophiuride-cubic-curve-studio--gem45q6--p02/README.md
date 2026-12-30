# Ophiuride 蛇尾三次代数曲线工作室

- **项目编号**：`ophiuride-cubic-curve-studio--gem45q6--p02`（Batch `20261231-gem-45q6` / `P02`）
- **分类**：A — 交互式数学/几何/混沌可视化工作室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

采用精确有理参数化 x = t(at−b)/(1+t²), y = t²(at−b)/(1+t²) 绘制三次曲线 x(x²+y²) = y(ay−bx)，实时标注原点结点 (0,0)、渐近线 x=a 与三次隐式残差。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 704 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #1 建议将 y 视口与参数 a 解耦以消除大 a 小 b 时的横向压缩、居中画布基线 cy=H/2，并补充 (0,0) 结点与渐近线 x=a 标签（Node vm 校验通过）。

## 权威参考（≥3）

- [Mathcurve: Ophiuride (Cubic Plane Curve)](https://mathcurve.com/courbes2d.gb/ophiuride/ophiuride.shtml)
- [Wolfram MathWorld: Ophiuride](https://mathworld.wolfram.com/Ophiuride.html)
- [MacTutor History of Mathematics: Famous Curves Index](https://mathshistory.st-andrews.ac.uk/Curves/)
