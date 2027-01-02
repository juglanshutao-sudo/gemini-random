# Mattermost config.json 离线安全配置审计器

- **批次 / 槽位**: `20261230-g21a` / `P05`
- **分类**: `C` ｜ **探索研发**: `False` ｜ **真实需求**: `True`
- **入口**: `src/auditor.py` ｜ **阶段**: `V3` ｜ **视觉验收**: `not_applicable_cli_only`

## 简介

离线扫描 Mattermost config.json，检测 SSRF 内网放行（IPv4/IPv6/CIDR/十进制 IP）、明文 SiteURL、不安全出站 TLS、开放注册、弱口令、通配 CORS 与未开启 MFA，支持 text/json/sarif 输出及 --fail-on 门禁。

## 核心机制

按空白分词并用 ipaddress 解析 AllowedUntrustedInternalConnections（修复子串匹配导致的 ::1 绕过与 110.0.0.0/8 误报）。

## V2 基准与测试结果

通过 V2 红队绕过与硬化误报单测（16/16 全绿），支持 CI --fail-on 退出码。

## V2 独立对抗评审整改摘要

- ipaddress 严格 CIDR/IPv6/十进制 IP 检测并修复 0.0.0.0/0 重叠误报。
- SiteURL 去空白校验、布尔/整数严格区分、新增 AllowCorsFrom 与 MFA 规则及 --fail-on 门禁。

## 公开可核验真实需求证据

- https://docs.mattermost.com/security-guide/security-updates
- https://nvd.nist.gov/vuln/detail/CVE-2026-96259
- https://secalerts.co/vulnerability/CVE-2026-4339
- https://www.sentinelone.com/vulnerability-database/cve-2026-22892/
- https://www.sentinelone.com/vulnerability-database/cve-2026-2462/

## 参考项目与文献

- https://docs.mattermost.com/administration-guide/configure/environment-configuration-settings
- https://docs.mattermost.com/deployment-guide/server/prepare-network
- https://docs.mattermost.com/administration-guide/configure/authentication-configuration-settings
- https://docs.mattermost.com/security-guide/security-guide-index
