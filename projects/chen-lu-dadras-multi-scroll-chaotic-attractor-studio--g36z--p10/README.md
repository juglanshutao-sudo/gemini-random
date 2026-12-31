# Chen / Lü / Dadras 多涡卷混沌吸引子交互实验室

- **批次与槽位**：`20261231-g36z` / `P10`
- **类别**：`A`（探索研发：`False`，真实需求：`False`）
- **当前阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **入口**：`web/index.html`

## 项目简介

纯离线 HTML5 Canvas 3D 投影与 Python RK4 参考内核双实现，支持 Chen、Lü、Dadras 经典多涡卷混沌吸引子实时旋转、参数微调、双轨蝴蝶效应发散演示与最大 Lyapunov 指数估算。

## 核心机制与 V2 整改亮点

V2 在 Python 内核的 `estimate_lyapunov()` 中增加零初始分离度校验与零距离保护，彻底消除零分离或重叠轨线导致的除零/NaN，并通过前端 JS 语法与 Python 单元测试双重验证。

## 快速运行与复验

```bash
直接用浏览器打开 web/index.html，或运行 python3 -m unittest discover -s tests
PYTHONPATH=. python3 -m unittest discover -s tests -v
```

## 参照项目与差距分析

- https://github.com/pmiloslavsky/strange_attractor_visualizer
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy

**差距分析**：常见吸引子可视化器多聚焦单系统 Lorenz/Rössler 且缺少量化 Lyapunov 估算；本作品在同一 3D 交互画布内并列集成 Chen、Lü 与 Dadras 四涡卷系统及可复现 Python RK4 验证内核。

## 真实需求证据

- N/A（探索/基础算法/交互类项目）

## 评审与验收摘要

- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **视觉检查**：`blocked_by_sandbox_chromium_zygote_verified_via_node_check_and_python_unittest`
- **整改结论**：R5 指出 estimate_lyapunov 在 eps<=0 或轨线重合时出现除零/NaN。V2 补充参数校验与非零距离保护并新增边界单测通过。
