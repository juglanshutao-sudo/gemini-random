# Fay Butterfly 蝴蝶超越极坐标曲线交互工作室

- **项目 ID**：`fay-butterfly-polar-transcendental-studio--gem63j6--p01`
- **所属批次**：`20261231-gem-63j6`（槽位 `P01`）
- **类别**：A · 数学曲线、几何与物理动力交互工作室
- **入口文件**：`index.html`
- **独立评审人数**：1

## 项目简介

交互式 Temple H. Fay 蝴蝶超越极坐标曲线工作室，精确绘制 r(θ) = e^{sin θ} − a cos(4θ) + sin⁵((2θ−π)/24)（完整周期 24π），实时计算 Simpson 弧长（经典参数下 L=428.781889）、极坐标扫掠面积（A=170.201333）与极坐标解析曲率。经 Node VM 数值复核，解析 polarCurvature 与有限差分 fdCurvature 最大偏差 2.13e-6。

## V0–V3 迭代与评审记录

- **V0**：完成历史 992 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证与首轮自检。
- **V2**：独立评审员 A 评 APPROVE：核验 24π 周期公式、polarCurvature 与有限差分最大偏差 2.13e-6，以及弧长 428.781889 与扫掠面积 170.201333 数值准确无误。
- **V3**：完成元数据与文档归档，通过全仓合规校验。

## 参考资料

- [Fay, T. H. (1989) — The Butterfly Curve, American Mathematical Monthly 96(5):442–443](https://www.jstor.org/stable/2325155)
- [Wolfram MathWorld — Butterfly Curve](https://mathworld.wolfram.com/ButterflyCurve.html)
- [MDN Web Docs — Canvas API 2D Rendering Context](https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D)
