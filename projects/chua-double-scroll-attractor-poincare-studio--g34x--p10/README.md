# Chua 双涡卷混沌吸引子与庞加莱截面交互工作室

- **批次与槽位**：`20261231-g34x` / `P10`
- **分类**：`A`（交互/系统引擎）
- **当前阶段**：`V3`（已完成 V0–V3 迭代与独立对抗评审整改）
- **主入口**：`web/index.html`

## 项目概述
基于 RK4 数值积分的 Chua 混沌电路三维相空间与庞加莱截面交互 Canvas 工作室，支持 α/β/m₀/m₁ 参数实时调节、双轨迹敏感初值对比、最大 Lyapunov 指数估算与 Python CLI 批处理验证。

## 核心机制与 V2 整改亮点
V2 补齐 steps<=0、dt<=0 等边界参数防护（消除 ZeroDivisionError）并新增独立命令行入口 src/chua_engine.py --help。

> **实测结论**：正 Lyapunov 指数验证双涡卷混沌态，庞加莱截面与三维相轨同步渲染。

## 参考项目与差距分析
- https://github.com/hukenovs/chaospy
- https://github.com/pmiloslavsky/strange_attractor_visualizer
- https://github.com/scipy/scipy

**差距分析**：常见吸引子演示仅画静态三维投影，缺少同步庞加莱截面采样与最大 Lyapunov 指数数值验证。本项目将 WebGL/Canvas 交互相图与可复现 Python RK4 核心统一交付。

## 快速运行与测试
```bash
PYTHONPATH=. python3 -m unittest discover -s tests -v
```
