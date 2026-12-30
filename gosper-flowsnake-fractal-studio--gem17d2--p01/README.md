# Gosper Flowsnake 六边形空间填充曲线交互工作室

- **项目 ID**：`gosper-flowsnake-fractal-studio--gem17d2--p01`
- **批次**：`20261230-gem-17d2`（槽位 `P01`）
- **类别**：`A` — 生成艺术与分形几何
- **入口文件**：`index.html`
- **独立评审数**：1 名
## 项目简介

基于 60° 六边形网格 L-System 规则的 Gosper Flowsnake 空间填充曲线交互可视化，支持 1–5 阶演化（最高 16,807 段）、分桶批量渲染与边界 Hausdorff 维数 ln(3)/ln(√7)≈1.129150 实时显示。

## V0–V3 迭代与独立评审闭环

- **V0**：零重叠查重（对照历史 256 项目）与 `lab/coordination` 登记。
- **V1**：完成核心功能实现、单元测试 / 数值校验与首轮实验运行。
- **V2（独立评审）**：独立评审 #1（PASS，轻微优化建议）：确认 1–5 阶线段数严格等于 7^order 且 Hausdorff 维数正确；建议 order=5 改用颜色分桶批量绘制、rAF 节流并将统计区改为 textContent。
- **V3（修复复验）**：按 36 色带分桶批量 stroke、添加 requestAnimationFrame 节流并将统计区替换为纯 textContent 更新，Node.js vm.Script 语法全通过。

## 真实权威参照

- [Martin Gardner (1976) — Mathematical Games: In which 'monster' curves force redefinition of the word 'curve' (Scientific American)](https://www.jstor.org/stable/24950502)
- [Benoit Mandelbrot (1982) — The Fractal Geometry of Nature](https://www.worldcat.org/title/8005477)
- [Prusinkiewicz & Lindenmayer (1990) — The Algorithmic Beauty of Plants](http://algorithmicbotany.org/papers/#abop)
