# 二维静电场偶极子等势线与电场线交互实验室

- **批次 / 槽位**：`20270101-g42c` / `P10`
- **类别**：`A`（探索研发：`False`，真实需求：`False`）
- **入口**：`web/index.html`
- **当前阶段**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

基于软化库仑势与二阶 Runge-Kutta (RK2) 积分器的静电场物理内核及 HTML5 Canvas 交互工作台，支持点击/Shift+点击实时放置正负点电荷并同步渲染等势带与电场流线。

## 核心机制与 V2 实测结果

V2 修复了 eps<=0 奇点除零与 trace_streamline 未透传 eps/step 校验缺陷，并将前端 Canvas 从一阶欧拉升级为 RK2 中点积分、新增等势带渲染与异号电荷近邻终止条件。

## 快速运行与复验

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

## 参照项目与差距分析

- https://github.com/pmiloslavsky/strange_attractor_visualizer
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy

- 本作品针对上述参照项目的体量或通用抽象，实现了轻量级、零外部重依赖、可直接单命令复现与单测验证的独立教学/工程版本，并补齐了边界防护与对抗评审回归测试。

## 真实需求证据

- 无（非真实需求安全审计配额项）
