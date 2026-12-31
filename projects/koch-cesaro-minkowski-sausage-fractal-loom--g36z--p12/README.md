# Koch / Cesàro / Minkowski Sausage 递归分形织机

- **批次与槽位**：`20261231-g36z` / `P12`
- **类别**：`A`（探索研发：`False`，真实需求：`False`）
- **当前阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **入口**：`web/index.html`

## 项目简介

纯离线 HTML5 Canvas 分形几何实验室与 Python 迭代生成器，支持 Koch 雪花、可调撕裂角 Cesàro 曲线与 8 段 Minkowski Sausage 曲线的逐级递归、Hausdorff 维数解析计算与 SVG 路径导出。

## 核心机制与 V2 整改亮点

基于复平面/二维仿射生成元迭代，精确计算理论 Hausdorff 维数（如 Koch log 4 / log 3 ≈ 1.2619、Minkowski Sausage 3/2 = 1.5000）与每级边数/周长缩放律，前后端算法一致。

## 快速运行与复验

```bash
直接用浏览器打开 web/index.html，或运行 python3 -m unittest discover -s tests
PYTHONPATH=. python3 -m unittest discover -s tests -v
```

## 参照项目与差距分析

- https://github.com/pmiloslavsky/strange_attractor_visualizer
- https://github.com/numpy/numpy
- https://github.com/scipy/scipy

**差距分析**：多数分形演示仅硬编码单一 Koch 雪花且缺少参数化 Cesàro 撕裂角与 Minkowski Sausage 维数对比；本项目提供三族同屏切换、实时 Hausdorff 维数公式显示与离线 SVG 导出。

## 真实需求证据

- N/A（探索/基础算法/交互类项目）

## 评审与验收摘要

- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **视觉检查**：`blocked_by_sandbox_chromium_zygote_verified_via_node_check_and_python_unittest`
- **整改结论**：R5 审查未发现 P0/P1 缺陷，确认 Hausdorff 维数、边数缩放与 SVG 导出正确；node --check 与 unittest 全部通过。
