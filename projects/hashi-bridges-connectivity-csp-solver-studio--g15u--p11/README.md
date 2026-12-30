# 数桥（Hashiwokakero）连通性约束求解工作室 (Hashi Bridges CSP Solver Studio)

- **批次 / 槽位**: `20261230-g15u` / `P11`
- **类别 / 标签**: `A` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive / Physics / Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

单文件交互式数桥（Hashiwokakero）解谜与 Python 约束满足（CSP）求解引擎，支持点击连桥（0/1/2 条循环）、实时度数/交叉/全图连通性校验以及回溯剪枝自动求解。

## 核心机制

基于网格正交邻接自动生成候选边集与冲突交叉矩阵，求解器维护度数下界剪枝与非交叉约束，并支持任意非连续岛屿 ID 映射。

## V2–V3 实测结果与验收结论

通过 CSP 求解（含非连续 ID 10..90）与真实交叉桥拦截单测，以及前端 JS node --check 语法核验。

## V2 独立对抗评审整改摘要

- 修复独立评审指出的 HIGH UI 缺陷：在 index.html validate() 中补全 edgesCross() 交叉检测，杜绝含交叉桥仍误报 SOLVED。
- 重构 hashi_engine.py 使用岛屿 id->idx 内部映射，彻底移除对 0..n-1 连续索引的隐式假设。
- 修复测试套件中空字典假阳性用例，改为构造真实十字交叉桥验证 edges_cross() 与 validate_hashi() 精准拦截。

## 参考项目与文献

- https://www.nikoli.co.jp/en/puzzles/hashiwokakero/
- https://www.semanticscholar.org/paper/Hashiwokakero-is-NP-complete-Andersson/c4e6b90f43ba014aae838a83b6bce371509e6ce7
- https://github.com/PhoenixSmaug/hashi
- https://github.com/erthium/hashiwokakero
