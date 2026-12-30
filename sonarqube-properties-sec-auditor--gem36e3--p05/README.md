# SonarQube sonar.properties 静态安全审计器

- **项目编号**: `sonarqube-properties-sec-auditor--gem36e3--p05`（批次 `20261231-gem-36e3` / 槽位 `P05`）
- **分类**: C — 真实运维安全审计与协议调试工具
- **入口文件**: `audit_sonar.py`
- **独立评审数**: 1

## 概述

检测 sonar.properties 中的绑定暴露、关闭强制认证、硬编码 JDBC/JWT 密钥、不安全 JMX 与 PostgreSQL 缺少 TLS sslmode 等风险。

## V3 修订与复验

V2 独立评审发现 SQ-DB-01 使用 and 导致 PostgreSQL 无 sslmode 或 sslmode=disable 被绕过；V3 已修复并增加对抗回归校验。

## 权威参照

- [SonarQube Docs — Security Hardening](https://docs.sonarsource.com/sonarqube/latest/setup-and-upgrade/configure-and-operate-a-server/environment-variables/)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
- [PostgreSQL Docs — SSL Mode Protection](https://www.postgresql.org/docs/current/libpq-ssl.html)
