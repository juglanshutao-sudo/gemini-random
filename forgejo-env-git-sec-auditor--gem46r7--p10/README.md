# Forgejo 自托管 Git 平台 .env 生产安全配置审计器

- **项目编号**：`forgejo-env-git-sec-auditor--gem46r7--p10`（批次 `20261231-gem-46r7` · 槽位 `P10`）
- **分类**：C · 真实运维安全配置审计器与 Web 协议调试器
- **状态**：已完成（V0–V3，独立评审 1 份）
- **入口文件**：`audit_forgejo.py`

## 项目概述

离线审计 Forgejo 生产环境变量（FORGEJO__*）的 7 项安全配置（SECRET_KEY/INTERNAL_TOKEN、INSTALL_LOCK、注册开关、ROOT_URL、远程 DB SSL、Webhook SSRF 与 COOKIE_SECURE）。

## V3 独立评审修复记录

V3 修复 [::1]:5432 IPv6 回环地址被 split(':') 误判的 Bug、扩展 Webhook SSRF 检测至 private/loopback 并强制远程 DB SSL_MODE（vuln=7, hardened=0）。

## 权威参照（References）

- [Forgejo Docs: Configuration Cheat Sheet](https://forgejo.org/docs/latest/admin/config-cheat-sheet/)
- [OWASP SSRF Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
- [CWE-614: Sensitive Cookie in HTTPS Session Without Secure Attribute](https://cwe.mitre.org/data/definitions/614.html)
