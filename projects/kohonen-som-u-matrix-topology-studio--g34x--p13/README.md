# Kohonen 自组织映射 (SOM) 与 U-Matrix 拓扑可视化工作室

- **批次与槽位**：`20261231-g34x` / `P13`
- **分类**：`D`（交互/系统引擎）
- **当前阶段**：`V3`（已完成 V0–V3 迭代与独立对抗评审整改）
- **主入口**：`web/index.html`

## 项目概述
纯手工实现的 Kohonen 自组织映射 (SOM) 交互训练工作室，支持二维网格权值实时演化、U-Matrix 邻域距离热力图、量化误差 (QE) 与拓扑误差 (TE) 实时曲线及 Python CLI 复现。

## 核心机制与 V2 整改亮点
V2 修复神经元总数 < 3 时 topographic_error 索引越界崩溃问题、增加网格尺寸与迭代参数边界校验并补充独立 CLI 入口。

> **实测结论**：实时联动网格折叠图与 U-Matrix 热力图，边界输入零崩溃。

## 参考项目与差距分析
- https://github.com/JustGlowing/minisom/
- https://github.com/numpy/numpy
- https://github.com/scipy/scipy

**差距分析**：MiniSom 等库面向脚本批处理，难以直观观察训练过程中网格折叠展开与 U-Matrix 聚类边界形成。本项目提供零依赖浏览器实时训练与双指标监控。

## 快速运行与测试
```bash
PYTHONPATH=. python3 -m unittest discover -s tests -v
```
