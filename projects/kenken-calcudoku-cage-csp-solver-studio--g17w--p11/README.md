# KenKen / Calcudoku 算术笼约束满足求解器与交互解谜工作室

- **批次 / 槽位**: `20261230-g17w` / `P11`
- **类别 / 标签**: `A` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `web/index.html`
- **独立评审**: 1 独立交互与系统评审 (Interactive/Systems QA)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

基于 MRV（最小剩余值）启发式与前向检验（Forward Checking）的 KenKen/Calcudoku 算术笼 + 拉丁方约束满足（CSP）求解器与交互解谜界面，支持 4×4 与 5×5 唯一解内置关卡、候选数推理提示、唯一解校验与逐步可视化求解。

## 核心机制

将拉丁方行列唯一约束与算术笼部分可行性剪枝（加/减/乘/除/单格相等）结合 MRV 回溯搜索，并对内置 4×4 与 5×5 关卡执行严格唯一解（len(solutions)==1）自动化验证。

## V2–V3 实测结果与验收结论

Python 单元测试 PASS（验证 4×4-unique 与 5×5-unique 全部存在且仅存在 1 个唯一解，且同步更新前端关卡定义），前端 JS 经 node --check 语法零错误。

## V2 独立对抗评审整改摘要

- 替换 V1 中无解的 4×4-classic 与前端无解 5×5 关卡，并进一步收紧 5×5-unique 算术笼确保前后端均严格唯一解（sols==1）。
- 增加单格 '=' 笼目标值域校验与全内置关卡唯一解自动化回归测试。

## 参考项目与文献

- https://en.wikipedia.org/wiki/KenKen
- https://arxiv.org/pdf/1606.01045
- https://en.wikipedia.org/wiki/AC-3_algorithm
