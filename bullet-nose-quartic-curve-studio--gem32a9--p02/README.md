# 弹头四次曲线（Bullet-Nose Curve）双渐近线与第一象限解析积分工作室

- **项目编号**：`bullet-nose-quartic-curve-studio--gem32a9--p02`
- **所属批次**：`20261230-gem-32a9`（槽位 `P02`）
- **类别**：`A` — 交互式数学几何与物理视觉实验室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

研究有理四次弹头曲线 a^2/x^2 - b^2/y^2 = 1（显式分支 y=±bx/√(a^2-x^2)），交互验证垂直渐近线 x=±a、原点双切线斜率 ±b/a 以及第一象限截断面积 ab(1-√(1-c^2)) 与 Simpson 数值积分（误差 < 3e-10）。

## V0–V3 迭代与评审记录

- **V0**：完成零重叠立项核查、真实参照调研与 `lab/coordination` 登记。
- **V1**：完成核心源码实现与真实测试/基准验证。
- **V2 独立评审**：独立评审员 #1 核验曲线方程、原点切线斜率与第一象限解析面积公式（a=3,b=2,c=0.8 误差 2.02e-10），裁定 APPROVE（含 1 项 UI 辅助线建议）。
- **V3 修复复验**：复验数值公式与 Node vm.Script 语法检查全部通过。

## 权威参照

- [Wolfram MathWorld — Bullet Nose](https://mathworld.wolfram.com/BulletNose.html)
- [Wikipedia — Bullet-nose curve](https://en.wikipedia.org/wiki/Bullet-nose_curve)
- [2D Curves — Bullet Nose](https://2dcurves.com/quartic/quarticbn.html)
