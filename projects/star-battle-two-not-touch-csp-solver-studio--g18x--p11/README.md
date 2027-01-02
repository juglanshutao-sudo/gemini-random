# Star Battle (Two Not Touch) 区域星星约束满足求解与互动工作室

- **槽位 / 批次**: `P11` / `20261230-g18x`
- **分类**: `A` | **探索研发**: `否` | **真实需求**: `否`
- **入口**: `web/index.html`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `blocked_by_sandbox_chromium_zygote`）

## 简介

实现 Star Battle 逻辑谜题的 CSP 约束传播、MRV 前瞻回溯求解器与可玩网页工作室，支持区域高亮、邻接八方向禁放校验、提示与唯一解验证。

## 核心机制

将行列/区域星数上限与 8 邻域互斥编码为 CSP 约束，配合前瞻剪枝与回溯计数验证盘面解唯一性。

## V2–V3 实测结果与验收结论

V2 单元测试与 `node --check web/app.js` 全部通过，求解器准确校验行/列/区域星数与 8 邻域互斥。无头 Chromium 受沙盒 zygote 限制。

## V2 独立对抗评审整改摘要

- 按评审要求加固无效盘面输入校验与唯一解计数上限控制。
- 增强前端互动交互逻辑与清晰的状态提示。

## 参考项目与文献

- https://www.puzzles.wiki/wiki/Star_Battle
- https://en.wikipedia.org/wiki/Constraint_satisfaction_problem
- https://en.wikipedia.org/wiki/Look-ahead_(backtracking)
- https://www.cs.toronto.edu/~fbacchus/Papers/BGCP95.pdf
