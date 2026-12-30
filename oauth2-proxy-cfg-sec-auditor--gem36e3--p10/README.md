# oauth2-proxy TOML/CFG 认证代理安全审计器

- **项目编号**: `oauth2-proxy-cfg-sec-auditor--gem36e3--p10`（批次 `20261231-gem-36e3` / 槽位 `P10`）
- **分类**: C — 真实运维安全审计与协议调试工具
- **入口文件**: `audit_oauth2_proxy.py`
- **独立评审数**: 1

## 概述

检查 cookie_secure、cookie_httponly、SameSite、硬编码 secret、多行 email_domains 通配符、TLS 校验禁用与 PKCE S256。

## V3 修订与复验

V2 独立评审指出多行 TOML 数组漏检 email_domains='*'；V3 已增加多行数组累积解析并通过回归校验。

## 权威参照

- [oauth2-proxy Docs — Configuration Options](https://oauth2-proxy.github.io/oauth2-proxy/configuration/overview/)
- [RFC 7636 — PKCE (S256)](https://datatracker.ietf.org/doc/html/rfc7636)
- [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
