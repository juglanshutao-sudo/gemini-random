# 独立对抗评审与 V2 整改复验记录 — P08 (`drupal-hardening-auditor--g44e--p08`)

- **批次**：`20270101-g44e`
- **评审覆盖**：1 independent adversarial reviewer (R4 Security Auditor QA)
- **视觉复验状态**：`not_applicable_cli_tool`
- **最终单测结论**：`PASSED`

## 评审发现与整改台账

| 评审角色 | 严重级别 | 发现问题 | V2 整改措施 | 复验结论 |
|---|---|---|---|---|
| R4 (Security Auditor QA) | P0 | 缺少 `drupal` 应用镜像守卫，自定义镜像名含 `mysql`/`postgres` 时误跳过版本检查。 | 新增主应用镜像优先识别并补充单测。 | 已修复并复验通过 |
| R4 (Security Auditor QA) | P0 | 列表引号环境变量丢弃与 `@sha256:` 未校验。 | 修复共享引擎解析与摘要校验。 | 已修复并复验通过 |
| R4 (Security Auditor QA) | P1/P2 | 长语法 `ports:`、`-rc` 版本排序与 SARIF 指纹缺失。 | 全部修复并通过 CLI 端到端检验。 | 已修复并复验通过 |

## 环境限制如实记录

- 远端推送：当前沙箱未注入 GitHub PAT，提交完整保存在本地多分支 Git 历史中（状态 `completed_local_pending_remote_push`），由归档包与一键推送命令交付。
- 浏览器截图：无头 Chromium 在沙箱内受 zygote 权限限制（`blocked_by_sandbox_chromium_zygote`）；探索类 PNG 图表（P01–P04）均通过真实视觉查看工具完成人工复验，前端脚本（P10–P13）通过 `node --check` 语法复验与 Python 数值内核 `unittest` 覆盖。
