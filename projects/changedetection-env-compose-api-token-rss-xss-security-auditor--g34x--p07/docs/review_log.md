# P07 独立对抗评审与 V0–V3 迭代记录

- **项目**：changedetection.io 离线配置与 Compose 令牌/RSS-XSS 审计器 (CVE-2026-71204 / 27645) (`changedetection-env-compose-api-token-rss-xss-security-auditor--g34x--p07`)
- **批次**：`20261231-g34x`
- **评审配置**：1 independent security red-team reviewer (R4)
- **视觉/静态核验**：`not_applicable_cli_auditor`

## 1. 参照项目与差距分析（立项 V0）
- https://github.com/advisories/GHSA-84vg-9r54-xpgh
- https://github.com/advisories/GHSA-mw8m-398g-h89w
- https://nvd.nist.gov/vuln/detail/CVE-2026-71204
- https://nvd.nist.gov/vuln/detail/CVE-2026-27645
- https://github.com/dgtlmoon/changedetection.io

changedetection.io 社区广泛使用官方镜像与 linuxserver.io 镜像双线部署，现有文档缺少面向双 CVE 与 RSS/API 令牌暴露的自动化离线配置核查工具。

## 2. 独立对抗评审发现与 V2 整改闭环
R4 发现未关闭文件句柄 ResourceWarning、linuxserver/changedetection 镜像漏识、纯空白密码绕过及 .env 制表符行内注释解析缺陷。V2 全部修复并通过 4/4 单元测试。

## 3. V3 最终复验结论
- 单元测试：`PYTHONPATH=. python3 -m unittest discover -s tests` 全部通过。
- 核心结果：双 CVE（71204 + 27645）独立规则审计，兼容官方与 linuxserver 镜像，零 ResourceWarning。
- 环境限制说明：无 GitHub PAT 凭据（`completed_local_pending_remote_push`）；沙箱无头 Chromium 不可用（`blocked_by_sandbox_chromium_zygote`），所有探索图表均经真实 PNG 视觉检查。
