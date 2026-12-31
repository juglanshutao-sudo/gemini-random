# Review & Iteration Log — P08 (kanboard-env-compose-proxy-authbypass-rce-csrf-security-auditor--g38b--p08)

## 1. 参照项目调研 (>=3 真实参照与差距分析)
- https://github.com/kanboard/kanboard
- https://www.sentinelone.com/vulnerability-database/cve-2026-21881/
- https://nvd.nist.gov/vuln/search?resultType=records&cpeFilterMode=cpe&cpeName=cpe:2.3:a:kanboard:kanboard:1.0.32:beta0:*:*:*:*:*:*

- **差距分析**: Kanboard 官方文档仅文字提醒反向代理头风险，缺少在 CI 阶段自动拦截版本漏洞与不安全代理/插件开关的离线工具；本审计器提供开箱即用的 SARIF 检查。

## 真实需求证据
- https://www.sentinelone.com/vulnerability-database/cve-2026-21881/
- https://nvd.nist.gov/vuln/search?resultType=records&cpeFilterMode=cpe&cpeName=cpe:2.3:a:kanboard:kanboard:1.0.32:beta0:*:*:*:*:*:*

## 2. 独立对抗评审与 V2 整改复验
- **评审角色**: 1 independent adversarial reviewer (R4 Red-Team Security)
- **主要问题与整改**: R4 发现 KANB-005 仅检查 true/1 未拦截 "on"，且 TRUSTED_PROXY_IPS=0.0.0.0/0 可绕过代理鉴权告警。V2 全部封堵并通过红队单测与 SARIF 复验。
- **V2 实测与验收结论**: V2 修复 KANB-005 对通配 CIDR 0.0.0.0/0、::/0 及布尔值 "on"/"yes" 的绕过漏洞，并同步共享引擎的引号/预发布/顺序弱口令/旁路过滤修复。
- **视觉核验状态**: `not_applicable_cli_tool`
- **自动化测试**: `python3 -m unittest discover -s tests -v` 全部通过（V2 整改后新增针对性回归测试）。

## 3. 环境限制如实记录
- 远端推送：`completed_local_pending_remote_push`（当前沙箱无 GitHub PAT，通过完整多分支归档与一键推送命令交付）。
- 浏览器渲染：`blocked_by_sandbox_chromium_zygote`（无头 Chromium 受沙箱 zygote 限制；Web 作品通过 `node --check web/app.js` 与 Python 内核单测验证，探索项目 4 面板 PNG 图表均已完成真实视觉检查）。
