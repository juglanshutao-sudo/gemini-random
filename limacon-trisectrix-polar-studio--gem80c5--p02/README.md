# 帕斯卡蜗线三等分角线 (Limaçon Trisectrix, r = a(1+2cosθ)) 极坐标工作室

- **项目编号**：`limacon-trisectrix-polar-studio--gem80c5--p02`（批次 `20270101-gem-80c5` / 槽位 `P02`）
- **类别**：Category A | **探索项目**：否 | **真实需求证据**：否 | **独立评审数**：1
- **入口文件**：`index.html`

## 项目简介
交互式帕斯卡蜗线家族 r(θ)=b+a·cosθ 与三等分角特例（b=a/2）几何工作室，支持心脏线/内环/凹陷/凸形形态连续切换，内置三等分角构造演示、实时解析曲率 κ(θ) 及切线法线叠加。

## V0–V3 迭代与复验记录
- **V0**：完成立项登记、需求/文献对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并完成首轮自动化测试与基准运行。
- **V2**：组织独立子智能体评审（共 1 名评审员）。
- **V3**：Reviewer-A 审阅结论 PASS_WITH_MINOR → V3 已为 analyticalCurvature 分母增加 den > 1e-12 奇点保护并修正副标题使其与实际绘制要素完全一致，Node VM 语法检查通过。

## 权威参照（≥ 3 项）
- [MathWorld — Limaçon & Limaçon Trisectrix](https://mathworld.wolfram.com/Limacon.html)
- [MacTutor History of Mathematics — Limaçon of Pascal](https://mathshistory.st-andrews.ac.uk/Curves/Limacon/)
- [2D Curves (Robert Ferréol) — Limaçon Trisectrix](https://mathcurve.com/courbes2d.gb/limacon/limacon.shtml)
