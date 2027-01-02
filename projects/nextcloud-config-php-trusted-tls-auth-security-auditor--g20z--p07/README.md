# Nextcloud config.php 受信域名、SSRF、反代 HTTPS 与暴力破解防护审计器

- **槽位 / 批次**: `P07` / `20261230-g20z`
- **分类**: `C` | **探索研发**: `否` | **真实需求**: `是`
- **入口**: `src/auditor.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

离线审计 Nextcloud config.php 配置，检测 trusted_domains 通配符（*、*.domain、0.0.0.0、::）、debug 生产开启、allow_local_remote_servers SSRF 风险、overwriteprotocol / overwrite.cli.url 明文降级、暴力破解保护关闭与弱明文数据库/SMTP 口令，输出 Text/JSON/SARIF 2.1.0。

## 核心机制

采用引号感知的 PHP 词法注释剥离器（完整保留字符串内部的 // 与 # 并维持精确行号），同时识别 PHP 数值真值 1/'1' 与子域通配符，彻底消除含 // 强口令被误截断的误报。

## V2–V3 实测结果与验收结论

V2 红队整改后单元测试全通，修复 'Abcdef//123456789' 强口令被 // 正则截断的误报与 # 注释含 ] 截断 trusted_domains 的漏洞，精准拦截 *.example.com、PHP 真值 1/'1'、明文 overwrite.cli.url 与禁用防爆破配置。

## V2 独立对抗评审整改摘要

- 编写引号感知的 _strip_php_comments 词法剥离器，修复含 // 密码误报与 # 注释含 ] 导致的 trusted_domains 截断。
- 扩展 trusted_domains 通配检测（*.domain / :: / ::ffff:0.0.0.0）、支持 PHP 1/'1' 布尔并新增 overwrite.cli.url 与 auth.bruteforce.protection.enabled 规则。

## 公开可核验需求证据

- https://github.com/nextcloud/security-advisories/security/advisories/GHSA-g8qc-xvwr-f684
- https://hackerone.com/reports/3576823
- https://nvd.nist.gov/vuln/detail/cve-2023-25162
- https://github.com/nextcloud/server/issues/53637

## 参考项目与文献

- https://docs.nextcloud.com/server/stable/admin_manual/configuration_server/config_sample_php_parameters.html
- https://docs.nextcloud.com/server/stable/admin_manual/configuration_server/reverse_proxy_configuration.html
- https://github.com/nextcloud/security-advisories
