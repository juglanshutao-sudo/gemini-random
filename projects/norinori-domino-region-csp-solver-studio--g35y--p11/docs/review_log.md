# V0–V3 迭代与对抗评审记录 — P11 (norinori-domino-region-csp-solver-studio--g35y--p11)

## 1. 参照项目调研与差距分析
- https://github.com/robx/pzprjs
- https://github.com/sabo2/pzprjs
- https://github.com/scipy/scipy

- **差距分析**：相较 pzprjs 仅做规则判题，本项目内置带剪枝的精确回溯求解器、唯一解验证器与实时区域计数/多米诺连通性诊断高亮。

## 2. 独立对抗评审覆盖
- **评审配置**：1 independent QA reviewer (R5 Systems/Interactive QA)
- **视觉/界面验证**：`blocked_by_sandbox_chromium_zygote`

## 3. 评审缺陷与 V2 整改闭环
- R5 (QA, P1): Python 端拒绝空/锯齿网格并抛 ValueError；JS 端去除硬编码 4x4 常量改为按当前题面行列动态布局与校验。

## 4. V3 最终复验结论
- **实测结果**：Python CSP solver unittest PASS (including empty/ragged grid guards); web/app.js node --check PASS with dynamic NxM board rendering.
- **自动化测试**：`unittest` 全部通过（`tests_passed: true`）。
- **交付状态**：`V3` / `completed_local_pending_remote_push`（因沙箱无 GitHub PAT，随完整多分支归档交付）。
