# 摩天大楼可见性约束 (Skyscrapers) CSP 求解与谜题工作室

- **槽位 / 批次**: `P11` / `20261230-g19y`
- **分类**: `A` | **探索研发**: `否` | **真实需求**: `否`
- **入口**: `web/index.html`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `blocked_by_sandbox_chromium_zygote`）

## 简介

基于拉丁方 AllDifferent 约束与四向可见性前缀剪枝的 Skyscrapers 逻辑谜题 CSP 求解器与前端交互工作室，支持唯一解验证、步进提示与 4×4/5×5 谜题实时游玩。

## 核心机制

将每行/列可见性线索转化为部分赋值时的上下界前缀剪枝（min/max 可见计数剪枝），结合 MRV（最小剩余值）回溯高效求解并验证解的唯一性。

## V2–V3 实测结果与验收结论

V2 引入部分前缀可见性剪枝并完善唯一解检测与不可解冲突检测，Python 核心单测全通，前端 JS 通过 `node --check`（无头 Chromium 受沙盒限制）。

## V2 独立对抗评审整改摘要

- 增加部分赋值时的可见性上下界前缀剪枝，大幅减少 5×5 谜题搜索节点数。
- 补齐冲突线索（无解返回空）与唯一解计数校验。

## 参考项目与文献

- https://www.cs.ru.nl/bachelors-theses/2022/Laura_Kolijn___1025724___Generating_and_Solving_Skyscrapers_Puzzles_Using_a_SAT_Solver.pdf
- https://aaai.org/papers/00362-aaai94-055-a-filtering-algorithm-for-constraints-of-difference-in-csps/
- https://ijcai.org/proceedings/2024/779
- https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/towers.html
