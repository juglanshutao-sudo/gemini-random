# Shakashaka 三角矩形精确 CSP 求解与交互谜题工作室

- **批次与槽位**：`20261231-g34x` / `P11`
- **分类**：`B`（交互/系统引擎）
- **当前阶段**：`V3`（已完成 V0–V3 迭代与独立对抗评审整改）
- **主入口**：`web/index.html`

## 项目概述
面向经典 Nikoli 逻辑谜题 Shakashaka 的交互式盘面工作室与回溯 CSP 求解器，支持 4 方向黑三角落子、线索计数反馈与轴对齐/45° 旋转白色矩形精确几何校验。

## 核心机制与 V2 整改亮点
V2 彻底重写白色区域几何校验器：通过 (u=r+c, v=r-c) 45° 坐标精确验证旋转矩形四角与内部填充，并修复 V1 中因校验桩漏判而实际无解的 diamond_4x4 预置盘面，同步 JS 端剪枝求解器与 CLI。

> **实测结论**：精确拒绝凹形/残缺三角白区并 100% 求解合法预置盘面。

## 参考项目与差距分析
- https://github.com/robx/pzprjs
- https://github.com/sabo2/pzprjs
- https://github.com/scipy/scipy

**差距分析**：pzprjs 侧重谜题录入与人工判题，缺少轻量级内置精确矩形几何证明器与可视化回溯提示。本项目在 Python 与前端双端实现完整旋转矩形判定与求解。

## 快速运行与测试
```bash
PYTHONPATH=. python3 -m unittest discover -s tests -v
```
