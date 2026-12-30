# Cesàro 撕裂正方形分形曲线与可调角交互工作室

- **项目 ID**：`cesaro-torn-square-fractal-studio--gem21b8--p01`
- **所属批次**：`20261230-gem-21b8`（槽位 `P01`）
- **分类**：A — 分形几何与交互可视化
- **定位与评审**：标准独立研发项目（1 名独立评审）
- **入口文件**：`index.html`

## 项目简介

交互式 Cesàro 分形（Torn Square）曲线与封闭四边撕裂正方形工作室，支持 60°–88° 连续折角调节、递归深度 0–6、Hausdorff 维数实时计算、路径递进播放与 PNG 导出。

## 运行与验证

在浏览器打开 `index.html` 即可交互体验。

## V0–V3 迭代记录

- **V0**：完成历史 320 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-21b8。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #1 经 Python 几何核验确认四段收缩比、闭合正方形对称性及 Hausdorff 维数公式精确无误，Node.js 语法校验 PASS。
- **V3**：保持经独立评审验证的 0–6 层安全渲染上限与 60°–88° 连续维数统计，完成元数据与目录归档。

## 权威参照

- [Wolfram MathWorld — Cesàro Fractal](https://mathworld.wolfram.com/CesaroFractal.html)
- [Benoit B. Mandelbrot (1982) — The Fractal Geometry of Nature](https://en.wikipedia.org/wiki/The_Fractal_Geometry_of_Nature)
- [Larry Riddle — Cesàro Sweep & Torn Square Fractal](https://larryriddle.agnesscott.org/ifs/kcurve/kcurve.htm)
