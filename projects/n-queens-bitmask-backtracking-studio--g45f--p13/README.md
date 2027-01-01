# N 皇后位掩码全解枚举（OEIS A000170）与最小冲突交互工作室

- **批次 / 槽位**：`20270101-g45f` / `P13`
- **分类**：`D`（探索研发：`False`，真实需求：`False`）
- **入口**：`web/index.html`
- **状态**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

结合位运算回溯精确枚举（验证 OEIS A000170 解数）与大尺度 Min-Conflicts 局部搜索求解器的 N 皇后交互工作室，支持浏览前 200 个合法解与鼠标悬停高亮皇后攻击射线。

## 核心机制与 V2 整改结论

V2 修复 `solve_min_conflicts(n)` 对 `n<=0` 静默返回非法空列表 `[]` 的缺陷（改为抛出 `ValueError`）并清理死变量（R5 P1），同时修复前端 `render()` 与 `nInput` 不同步的问题并实装悬停攻击射线高亮以匹配标题承诺（R5 P1）。

## 真实参照项目与差距分析

- https://github.com/google/or-tools
- https://github.com/TheAlgorithms/Python
- https://github.com/aimacode/aima-python

**差距分析**：AIMA-Python 提供教学版 Min-Conflicts 而未附带位掩码全解枚举与可视化攻击射线；本项目将两种范式与交互式棋盘融合在同一工程中。

## 独立对抗评审与验收

- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive Studios & Systems QA)
- **评审与整改摘要**：R5 发现 `solve_min_conflicts(0/-3)` 返回非法空解、前端 `render()` 未锁定已加载 `curN` 及缺少攻击射线绘制。V2 全部修复并补齐单测。
- **视觉验证状态**：`blocked_by_sandbox_chromium_zygote`
- **自动化测试**：`python3 -m unittest discover -s tests` 全部通过。
