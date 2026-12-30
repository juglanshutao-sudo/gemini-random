# Hitori 逻辑约束与连通性求解工作室

- **批次 / 槽位**: `20261230-g13s` / `P11`
- **类别 / 标签**: `A` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/Visual/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

完整的 Nikoli Hitori（数墙/去重）交互解谜与约束求解工作室，内置迭代约束传播 + BFS 白格连通性剪枝求解器、唯一解随机题生成器与分步逻辑提示系统。

## 核心机制

结合三项核心规则（行列无重复白格、黑格四邻域不相邻、所有白格全局四连通），通过迭代约束传播（黑格邻域必白、白格同行同列同值必黑）大幅压缩搜索树，并支持 `generate_hitori` 唯一解生成与 `get_hint` 交互提示。

## V2–V3 实测结果与验收结论

全部 V2 求解器、生成器与提示系统单元测试 PASS：验证 5x5–8x8 棋盘约束传播加速求解、连通性合法判定、唯一解 `generate_hitori` 及 `get_hint` 精准定位冲突与推理步（浏览器截图受容器 zygote 限制如实标记）。

## V2 独立对抗评审整改摘要

- 将朴素回溯升级为迭代约束传播 + 连通性剪枝求解，大幅降低中大型棋盘分支因子。
- 新增保证可解与唯一性的随机题生成器 `generate_hitori` 及可解释分步提示 `get_hint`，并同步集成至前端交互界面。

## 参考项目与文献

- https://www.nikoli.co.jp/en/puzzles/hitori/
- https://arxiv.org/html/2608.00768v1
- https://www.cs.ru.nl/bachelors-theses/2021/Gerhard_van_der_Knijff___1006946___Solving_and_generating_puzzles_with_a_connectivity_constraint.pdf
- https://github.com/RonMidthun/hitori.py
- https://github.com/johnmorrisdotca/kazu
