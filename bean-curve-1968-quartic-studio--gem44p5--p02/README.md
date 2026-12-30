# Cundy-Rollett 豆形四次曲线（Bean Curve, 1968）几何工作室

- **项目编号**：`bean-curve-1968-quartic-studio--gem44p5--p02`（Batch `20261231-gem-44p5` / `P02`）
- **分类**：A — 交互式数学/几何/混沌可视化工作室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

精确绘制四次代数曲线 x⁴ + x²y² + y⁴ = ax(x² + y²) 的交互式工作室，支持极坐标解析采样、尺度参数 a 实时调节、面积/周长数值积分与曲率热力着色。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 688 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #1 发现修正动态缩放公式 scale = Math.min((W*0.68)/a, (H*0.42)/(0.67*a))，彻底消除 a 调大至 2.5 时的纵向画布裁切（Node vm 校验通过）。

## 权威参考（≥3）

- [Wolfram MathWorld: Bean Curve](https://mathworld.wolfram.com/BeanCurve.html)
- [H. M. Cundy & A. P. Rollett, Mathematical Models (Oxford, 1961/1968)](https://en.wikipedia.org/wiki/Bean_curve)
- [MacTutor History of Mathematics: Famous Curves Index](https://mathshistory.st-andrews.ac.uk/Curves/)
