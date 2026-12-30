# Futoshiki 不等式拉丁方约束满足求解工作室 (AC-3 + MRV)

- **批次 / 槽位**: `20261230-g16v` / `P11`
- **类别 / 标签**: `A` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive & Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

可交互 5×5 Futoshiki 不等式拉丁方逻辑谜题与双端（Python/JS）AC-3 弧相容 + MRV 最小剩余值回溯求解工作室，支持手动填写校验、一键求解与重置初始提示。

## 核心机制

将拉丁方行列唯一约束与有向不等式链统一编码进 AC-3 队列剪枝，前端 CSS 网格采用 44px/22px 交替轨宽彻底消除单元格与不等号重叠。

## V2–V3 实测结果与验收结论

Python 单元测试 3/3 通过（含 5×5 求解、畸形维度拒检与无解环检测），index.html 内联 AC-3+MRV 求解器通过 node --check 语法校验。

## V2 独立对抗评审整改摘要

- 修复 P0 校验器漏洞：validate_futoshiki 入口强制检查 len(grid)==n、各行长度及不等式坐标越界，消除 IndexError 与宽行误判 OK。
- 修复前端 .grid 列宽 34px<42px 导致的单元格重叠缺陷（改为 44px/22px 交替轨宽），并在前端完整接入 Solve (AC-3+MRV) 与 Reset Givens。

## 参考项目与文献

- https://www.cs.ubc.ca/~mack/Publications/b2hd-AI77.html
- https://www.semanticscholar.org/paper/Consistency-in-Networks-of-Relations-Mackworth/70f3161f62a4a43580eb47d2157e98e880738594
- https://people.engr.tamu.edu/andreas-klappenecker/csce411-s17/csce411-platin-squares.pdf
- https://github.com/bissessk/Futoshiki-Solver-using-Backtracking-and-Forward-Checking
