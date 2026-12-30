# 模乘心形线 / 肾形线包络与光学焦散工作室

- **项目 ID**：`epicycloid-cardioid-caustics-studio--gem17d2--p02`
- **批次**：`20261230-gem-17d2`（槽位 `P02`）
- **类别**：`A` — 生成艺术与分形几何
- **入口文件**：`index.html`
- **独立评审数**：1 名
## 项目简介

交互式展示圆周模乘弦映射 i → (k·i) mod N 形成的心形线（k=2）、肾形线（k=3）及高阶外摆线光学焦散包络，支持连续倍率与预设切换。

## V0–V3 迭代与独立评审闭环

- **V0**：零重叠查重（对照历史 256 项目）与 `lab/coordination` 登记。
- **V1**：完成核心功能实现、单元测试 / 数值校验与首轮实验运行。
- **V2（独立评审）**：独立评审 #1（PASS，轻微建议）：确认模乘映射与整数尖点数 |k-1| 正确；建议非整数 k 时标注非闭合近似包络，并在手动拖动滑块时同步更新预设下拉框。
- **V3（修复复验）**：新增 Custom 预设项并与倍率滑块联动，非整数倍率明确标注近似非闭合包络及接缝提示。

## 真实权威参照

- [Burkard Polster (Mathologer) — Times Tables, Mandelbrot and the Heart of Mathematics](https://www.youtube.com/watch?v=qhbuKbxJsk8)
- [Eric W. Weisstein — Cardioid & Nephroid Catacaustics (Wolfram MathWorld)](https://mathworld.wolfram.com/Cardioid.html)
- [J. Dennis Lawrence (1972) — A Catalog of Special Plane Curves (Dover)](https://store.doverpublications.com/products/9780486602882)
