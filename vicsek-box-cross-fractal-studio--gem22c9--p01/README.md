# Vicsek 十字/斜十字分形与盒维数交互工作室

- **项目 ID**：`vicsek-box-cross-fractal-studio--gem22c9--p01`
- **所属批次**：`20261230-gem-22c9`（槽位 `P01`）
- **分类**：A — 分形几何与交互可视化
- **定位与评审**：标准独立研发项目（1 名独立评审）
- **入口文件**：`index.html`

## 项目简介

交互式 Vicsek 分形工作室，支持十字（Plus +）与斜十字（Saltire ×）双模式、递归深度 0–5（最高 5⁵=3,125 子正方形）、Hausdorff 维数 ln(5)/ln(3)≈1.464974 与面积比 (5/9)^n 实时统计及 PNG 导出。

## 运行与验证

在浏览器打开 `index.html` 即可交互体验。

## V0–V3 迭代记录

- **V0**：完成历史 336 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-22c9。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #1 核验 Plus 与 Saltire 偏移表、n=0..5 正方形数（5^n）、面积比与 Hausdorff 维数 1.464974 全部精确，Node.js 语法校验 PASS。
- **V3**：保持经独立评审验证的双模式递归渲染与最小 1px 防消失保护，完成元数据与目录归档。

## 权威参照

- [Wolfram MathWorld — Box Fractal (Vicsek Fractal)](https://mathworld.wolfram.com/BoxFractal.html)
- [Tamás Vicsek (1983) — Fractal models for diffusion controlled aggregation (J. Phys. A)](https://iopscience.iop.org/article/10.1088/0305-4470/16/17/003)
- [Wikipedia — Vicsek Fractal](https://en.wikipedia.org/wiki/Vicsek_fractal)
