# 龙曲线折纸序列与四变体 L-System 分形织机

- **批次与槽位**：`20261231-g34x` / `P12`
- **分类**：`A`（交互/系统引擎）
- **当前阶段**：`V3`（已完成 V0–V3 迭代与独立对抗评审整改）
- **主入口**：`web/index.html`

## 项目概述
支持 Heighway 龙曲线、Twin-Dragon、Levy-C 与 Terdragon 四种分形变体的交互式折纸与 L-System Canvas 织机，内置阶数/折叠角连续演化、盒维数估计与真实矢量 SVG 导出。

## 核心机制与 V2 整改亮点
V2 修复 Export SVG 按钮误导出 PNG 的缺陷（生成真实 SVG polyline 矢量下载）、实现 Python 与 JS 四变体完全一致的生成规则、增加指数爆炸阶数上限保护与 CLI 入口。

> **实测结论**：四变体双端 100% 几何对齐，真 SVG 导出与盒维数验证均通过。

## 参考项目与差距分析
- https://github.com/pmiloslavsky/strange_attractor_visualizer
- https://github.com/numpy/numpy
- https://github.com/scipy/scipy

**差距分析**：常见龙曲线演示多仅支持固定 90° Heighway 单变体且只导出位图。本项目统一四类经典分形折纸曲线，并提供连续折叠角动画、盒维数估算与真矢量 SVG 导出。

## 快速运行与测试
```bash
PYTHONPATH=. python3 -m unittest discover -s tests -v
```
