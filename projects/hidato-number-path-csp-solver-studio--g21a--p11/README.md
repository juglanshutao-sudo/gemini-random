# Hidato / Numbrix 哈密顿路径 CSP 求解器工作室

- **批次 / 槽位**: `20261230-g21a` / `P11`
- **分类**: `A` ｜ **探索研发**: `False` ｜ **真实需求**: `False`
- **入口**: `src/hidato_solver.py` ｜ **阶段**: `V3` ｜ **视觉验收**: `blocked_by_sandbox_chromium_zygote`

## 简介

支持 8 邻域 Hidato 与 4 邻域 Numbrix 的 Warnsdorff 启发式 + 切比雪夫/曼哈顿距离剪枝 CSP 求解器，提供解唯一性计数与交互式浏览器 JS 求解端。

## 核心机制

前置验证非空矩形与重复线索冲突，并加入下个锚点距离剪枝与浏览器端 DFS 求解器。

## V2 基准与测试结果

修复 V1 不可解 4×4 蛇形谜题线索，单测验证解合法性、唯一性计数、空盘与重复线索拒收；node --check 通过。

## V2 独立对抗评审整改摘要

- 前置盘面合法性校验与 count_solutions 唯一性检查。
- web/app.js 补齐真实可运行的浏览器端 DFS 求解与重置接口。

## 参考项目与文献

- https://www.ibr.cs.tu-bs.de/courses/ws2223/ag/papers/Ch8/1982-Itai_GridGraphs.pdf
- https://arxiv.org/abs/2405.08377
- https://en.wikipedia.org/wiki/Hidato
- https://en.wikipedia.org/wiki/Constraint_satisfaction_problem
