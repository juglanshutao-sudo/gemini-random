# 分形织布机工作室 (Vicsek 十字 / Sierpinski 地毯 / Lévy C 曲线 + SVG 导出)

- **批次 / 槽位**: `20261231-g37a` / `P12`
- **类别**: `A`（探索研发：`False`，真实需求：`False`）
- **状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `web/index.html`

## 项目简介
支持 Vicsek 分形、Sierpinski 地毯与 Lévy C 曲线的实时 Canvas 分形渲染器与 Python 几何生成/豪斯多夫维数计算/SVG 矢量导出引擎。

## 核心机制与 V2 整改亮点
精确计算自相似分形的豪斯多夫维数（Vicsek log5/log3、Sierpinski log8/log3、Lévy C 边界维数）并生成迭代几何体；V2 修正前端 Lévy C 曲线深度循环错配（对齐 2^d 步迭代）并补齐 Python `export_svg` 矢量导出功能。

## 参照项目与差距分析
- https://github.com/pmiloslavsky/strange_attractor_visualizer
- https://github.com/numpy/numpy
- https://github.com/scipy/scipy

**差距分析**：多数分形网页仅做位图绘制而无精确维数计算与矢量输出；本工作室将三类经典迭代分形与 SVG 矢量导出及豪斯多夫维数核统一集成。

## 独立对抗评审与复验
- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **评审摘要**：R5 发现前端 Lévy C 曲线迭代次数 `k<d*2` 与真实深度不匹配且缺少 `export_svg` 导出函数。V2 全部修复并通过单元测试与 `node --check` 复验。
- **自动化测试**：`python3 -m unittest discover -s tests -v` 全部通过。
