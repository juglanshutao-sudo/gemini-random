# Review & Iteration Log — P05 (moodle-env-compose-rce-authbypass-db-security-auditor--g38b--p05)

## 1. 参照项目调研 (>=3 真实参照与差距分析)
- https://github.com/moodle/moodle
- https://moodle.org/mod/forum/discuss.php?d=473314
- https://nvd.nist.gov/vuln/detail/CVE-2026-102580

- **差距分析**: 官方 Moodle 镜像与安全公告仅提供版本说明，缺少部署前离线校验 Compose/.env 版本分支、口令熵与端口绑定的 SARIF CI 工具；本审计器零依赖直接落地 CI 门禁。

## 真实需求证据
- https://moodle.org/mod/forum/discuss.php?d=473314
- https://nvd.nist.gov/vuln/detail/CVE-2026-102580
- https://www.sentinelone.com/vulnerability-database/cve-2026-102580/
- https://www.sentinelone.com/vulnerability-database/cve-2026-102583/

## 2. 独立对抗评审与 V2 整改复验
- **评审角色**: 1 independent adversarial reviewer (R4 Red-Team Security)
- **主要问题与整改**: R4 发现引号环境变量列表项键值损坏、sidecar 子串过滤误杀 moodle-nginx、预发布后缀 -a1 漏报、顺序弱口令逃逸与 *_FILE 误报。V2 全部修复并新增红队回归单测与 SARIF 2.1.0 CLI 复验。
- **V2 实测与验收结论**: V2 响应 R4 红队审计，修复带引号 YAML 列表项 - "KEY=VAL" 解析、区分应用镜像 myorg/moodle-nginx 与旁路 exporter/db 容器、扩展 -a1/-snapshot 预发布版本匹配、增加连续弱口令（如 1234567890abcdef）检测并支持 Docker Secrets *_FILE 免误报。
- **视觉核验状态**: `not_applicable_cli_tool`
- **自动化测试**: `python3 -m unittest discover -s tests -v` 全部通过（V2 整改后新增针对性回归测试）。

## 3. 环境限制如实记录
- 远端推送：`completed_local_pending_remote_push`（当前沙箱无 GitHub PAT，通过完整多分支归档与一键推送命令交付）。
- 浏览器渲染：`blocked_by_sandbox_chromium_zygote`（无头 Chromium 受沙箱 zygote 限制；Web 作品通过 `node --check web/app.js` 与 Python 内核单测验证，探索项目 4 面板 PNG 图表均已完成真实视觉检查）。
