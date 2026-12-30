# Talbot's Curve 椭圆负垂足曲线工作室

- **项目编号**：`talbot-elliptic-evolute-curve-studio--gem40j7--p02`
- **批次 / 槽位**：`20261231-gem-40j7` / `P02`
- **类别**：`A`（交互数学曲线与混沌动力学可视化）
- **入口文件**：`index.html`
- **独立评审人次**：1

## 项目简介

交互式可视化 Talbot 曲线（椭圆 x²/a²+y²/b²=1 的负垂足曲线），精确呈现 x=(a²+f²sin²t)cos t/a、y=(a²−2f²+f²sin²t)sin t/b 参数轨迹与 e>1/√2 四尖点相变阈值（包络最大残差 8.88e-16）。

## 迭代记录（V0—V3）

- **V0**：完成零重叠核查与 `lab/coordination` 登记。
- **V1**：完成核心实现与自动化测试/基准实验。
- **V2**：完成 1 名独立只读评审员深度审查。
- **V3**：V2 独立评审 MINOR：确认参数方程残差 8.88e-16 及 e>1/√2 尖点阈值无误；V3 按建议修复 b>=a 钳位时未同步滑块 DOM 值 sb.value 的 UI 失步问题，Node vm.Script 复验通过。

## 权威参照

- [Wolfram MathWorld — Talbot's Curve](https://mathworld.wolfram.com/TalbotsCurve.html)
- [MacTutor History of Mathematics — Talbot's Curve](https://mathshistory.st-andrews.ac.uk/Curves/Talbots/)
- [MathCurve — Talbot's Curve (Courbe de Talbot)](https://mathcurve.com/courbes2d.gb/talbot/talbot.shtml)
