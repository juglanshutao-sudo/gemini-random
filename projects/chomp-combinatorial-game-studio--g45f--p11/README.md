# Chomp 组合博弈精确 P/N 态记忆化求解交互工作室

- **批次 / 槽位**：`20270101-g45f` / `P11`
- **分类**：`B`（探索研发：`False`，真实需求：`False`）
- **入口**：`web/index.html`
- **状态**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

经典非对称组合博弈 Chomp 的精确记忆化求解器与交互式 Canvas 对弈工作室，利用非递增行长元组压缩状态空间，实时判定任意残局的必胜（N-position）/必败（P-position）属性并给出最优提示步。

## 核心机制与 V2 整改结论

V2 修复 Canvas 渲染与点击命中坐标直接读取未应用输入框导致错位的缺陷（改为锁定活跃棋盘尺寸 `boardRows`/`boardCols` 并钳位 `[2,6]`×`[2,7]`）（R5 P1），同时在 Python 核拒绝 `bool` 参数并补充越界吃子与非法棋盘单测（R5 P1/P2）。

## 真实参照项目与差距分析

- https://github.com/cgsuite/cgsuite
- https://github.com/bggames/combinatorial-games
- https://github.com/google-deepmind/open_spiel

**差距分析**：CGSuite/OpenSpiel 面向广义博弈框架与学习算法，本项目以零依赖单页 Canvas 直观呈现 Chomp 的策略窃取定理与即时最优落子提示。

## 独立对抗评审与验收

- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive Studios & Systems QA)
- **评审与整改摘要**：R5 发现前端编辑输入框未点重置即偏移点击命中坐标及未钳位输入（P1），以及 Python 核缺少 `bool` 校验与越界测试。V2 全部修复。
- **视觉验证状态**：`blocked_by_sandbox_chromium_zygote`
- **自动化测试**：`python3 -m unittest discover -s tests` 全部通过。
