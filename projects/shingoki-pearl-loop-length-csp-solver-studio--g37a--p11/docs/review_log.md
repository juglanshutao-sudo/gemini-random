# 独立对抗评审与 V0–V3 迭代日志 (P11)

- **项目**: `shingoki-pearl-loop-length-csp-solver-studio--g37a--p11`
- **批次**: `20261231-g37a`
- **评审覆盖**: 1 independent adversarial reviewer (R5 Interactive/Systems QA)

## 1. 参照项目与差距分析（立项 V0）
- https://github.com/robx/pzprjs
- https://github.com/sabo2/pzprjs
- https://github.com/numpy/numpy

- **差距分析**: 传统网页谜题播放器侧重手动游玩而缺少独立可嵌入的 Python CSP 求解/验证核；本作品同时提供严谨后端求解验证与零依赖前端交互板。

## 2. 独立对抗评审发现与 V2 整改闭环
- **核心发现与修复**: R5 发现重复反向边绕过 verify_solution 校验（P0）及 straight_len 未归一化、未拒绝非法珠子颜色。V2 全面修复并新增回归单测验证通过。
- **核心实现更新**: 基于回溯剪枝与连通单回路校验实现完整 CSP 求解器；V2 修复 verify_solution 对重复反向边 (u,v)/(v,u) 的漏检缺陷，规范化无向边键与 straight_len 计算，并增加非法珠子颜色与越界坐标校验。

## 3. V3 验收核验
- **单元测试**: `PASS`
- **视觉/运行核验**: `syntax_and_engine_verified_chromium_blocked_by_sandbox`
- **交付状态**: `completed_local_pending_remote_push`（受沙箱无 GitHub PAT 限制，完整多分支本地仓库已打包交付）
