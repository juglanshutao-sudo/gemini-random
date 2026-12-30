# Deltoid / Astroid 摆线包络与渐屈线（Evolute）几何工作室

- **项目 ID**：`deltoid-astroid-evolute-studio--gem19f3--p02`
- **所属批次**：`20261230-gem-19f3`（槽位 `P02`）
- **类别**：`A` — 分形几何与数学可视化
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`

## 项目简介

交互演示 Deltoid（三尖摆线）、Astroid（星形线）、五尖内摆线与椭圆的法线束包络、解析渐屈线（Evolute）及实时密切圆（曲率圆）。

## 使用与验证

在浏览器中打开 `index.html`，切换曲线族、调节法线束密度与采样角 t 观察密切圆与渐屈线包络。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 288 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-19f3。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #1（MAJOR）：中心有限差分核验 4 条曲线一/二阶导数及渐屈线公式误差均 <1.8e-7，但 V1 固定半径 R=165 与 360px 裁切阈值导致 Deltoid（3R=495px）与 Astroid（2R=330px）渐屈线超出画布边界。
- **V3**：按曲线族动态调整基圆半径（Deltoid R=78, Astroid R=115, Pentoid R=138）并将渐屈线半径上限放宽至 650px，确保全曲线族完整落入画布内无裁切。

## 权威参照（≥3）

- [Evolute — Wolfram MathWorld](https://mathworld.wolfram.com/Evolute.html)
- [Deltoid & Astroid Hypocycloids — MacTutor History of Mathematics](https://mathshistory.st-andrews.ac.uk/Curves/Deltoid/)
- [Manfredo P. do Carmo — Differential Geometry of Curves and Surfaces](https://www.pearson.com/en-us/subject-catalog/p/differential-geometry-of-curves-and-surfaces/P200000006262)
