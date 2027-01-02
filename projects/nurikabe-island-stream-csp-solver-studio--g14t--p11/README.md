# Nurikabe 岛屿与溪流 CSP 逻辑解谜工作室

- **批次 / 槽位**: `20261230-g14t` / `P11`
- **类别 / 标签**: `A` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/Visual/AI/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

基于约束满足与回溯剪枝（CSP）引擎的 Nikoli 经典 Nurikabe 岛屿-溪流逻辑解谜工作室，提供多难度内置关卡、基于规则的动态完赛校验、状态感知智能提示、实时 2×2 黑格池/孤岛/断流高亮与自动求解动画。

## 核心机制

Python 后端与前端 JS 均实现完整 Nikoli 规则校验器（无 2×2 黑色水池、所有黑格单连通、每座岛屿仅含唯一数字且面积严格等于该数字、岛屿之间四邻域不接触），接受任意合法解而非硬编码比对单一答案。

## V2–V3 实测结果与验收结论

全部 V2 规则校验、CSP 求解与状态感知提示单测 PASS：覆盖 5×5 与 7×7 谜题求解、合法解与 2×2 水池/断流非法盘面判定以及 `get_hint` 动态纠错；前端新增多关卡下拉切换与完整规则校验反馈。

## V2 独立对抗评审整改摘要

- 移除前端与单一静态解字符串比对的硬编码逻辑，重构为完整动态 Nurikabe 规则校验器，正确接受多解谜题的任意合法解。
- 将 `get_hint` 升级为状态感知（优先定位当前错误格或待定格），并在 HTML 界面补充多难度关卡选择器。

## 参考项目与文献

- https://www.nikoli.co.jp/en/puzzles/nurikabe/
- https://www.semanticscholar.org/paper/On-The-NP-Completeness-of-The-Nurikabe-Pencil-and-Holzer-Klein/4855b7160c651c8cc883def72348463fd77cdbed
- https://github.com/microsoft/nurikabe
- https://github.com/turtlegraphics/nurikabe
- https://www.cs.ru.nl/bachelors-theses/2021/Gerhard_van_der_Knijff___1006946___Solving_and_generating_puzzles_with_a_connectivity_constraint.pdf
