# P05 独立对抗评审与 V0–V3 迭代记录

- **项目**：Grocy 离线配置与 Compose 安全审计器 (CVE-2026-71236 / XSS / API / TLS) (`grocy-config-compose-xss-api-parser-tls-security-auditor--g34x--p05`)
- **批次**：`20261231-g34x`
- **评审配置**：1 independent security red-team reviewer (R4)
- **视觉/静态核验**：`not_applicable_cli_auditor`

## 1. 参照项目与差距分析（立项 V0）
- https://github.com/advisories/ghsa-c924-wcfj-cr8j
- https://nvd.nist.gov/vuln/detail/CVE-2026-71236
- https://github.com/grocy/grocy

Grocy 官方文档与通用容器扫描器不会联立审计 config.php、.env 与 docker-compose.yml 中的业务开关、CSP 头与 CVE-2026-71236 缓解基线。本工具提供纯离线单命令基线核查与 SARIF 输出。

## 2. 独立对抗评审发现与 V2 整改闭环
R4 发现 Compose 内联 environment 漏检、semver 预发布版本误判、@sha256/仓库端口拆分缺陷、YAML 注释误报、IPv6/PHP/CSP 正则绕过及 SARIF defaultConfiguration 缺失。V2 全部修复并通过 4/4 单元测试。

## 3. V3 最终复验结论
- 单元测试：`PYTHONPATH=. python3 -m unittest discover -s tests` 全部通过。
- 核心结果：覆盖 CVE-2026-71236 精确版本区间（含 prerelease）、Compose 内联环境与 PHP 配置交叉审计、SARIF 2.1.0 规范输出及 --fail-on 退出码。
- 环境限制说明：无 GitHub PAT 凭据（`completed_local_pending_remote_push`）；沙箱无头 Chromium 不可用（`blocked_by_sandbox_chromium_zygote`），所有探索图表均经真实 PNG 视觉检查。
