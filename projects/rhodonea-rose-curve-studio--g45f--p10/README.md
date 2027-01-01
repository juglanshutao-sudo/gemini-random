# 玫瑰曲线（Rhodonea）有理对称性、面积与弧长交互工作室

- **批次 / 槽位**：`20270101-g45f` / `P10`
- **分类**：`A`（探索研发：`False`，真实需求：`False`）
- **入口**：`web/index.html`
- **状态**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

基于极坐标方程 r = a cos((p/q)θ) 的双端（Python 精确数学核 + HTML5 Canvas 交互画布）工作室，精确推导约分频率、花瓣数、闭合周期与极坐标面积，并支持实时滑块探索与动态轨迹绘制。

## 核心机制与 V2 整改结论

V2 修复 `web/index.html` 标题中未渲染 LaTeX 及 `\f`/`\t` 控制字符转义损坏（R5 P0），修复拖动滑块后下一动画帧立即重置 `progress` 的 UX 问题（R5 P2），并在 Python 核中拒绝 `bool` 类型伪装整数（R5 P1）；极坐标面积公式与数值积分偏差 < 2e-14。

## 真实参照项目与差距分析

- https://github.com/desmosinc/desmos
- https://github.com/processing/p5.js
- https://github.com/3b1b/manim

**差距分析**：Desmos/p5.js 面向通用函数绘图，本项目专精于有理频率 p/q 的约分奇偶性分类定理（双奇闭合周期 qπ、否则 2qπ）与精确解析面积联动展示。

## 独立对抗评审与验收

- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive Studios & Systems QA)
- **评审与整改摘要**：R5 捕获 `web/index.html` 第 15 行控制字符损坏（P0）、Python 核接受 `bool`（P1）及滑块动画重置问题（P2）；V2 全部修复并通过 `unittest` 与 `node --check`。
- **视觉验证状态**：`blocked_by_sandbox_chromium_zygote`
- **自动化测试**：`python3 -m unittest discover -s tests` 全部通过。
