# P06 — OpenProject 自托管企业项目管理 `.env` 安全审计器

- **项目 ID**: `openproject-env-pm-sec-auditor--gem87j2--p06`
- **批次**: `20270101-gem-87j2` | **分类**: `C` (真实运维需求与离线安全审计工具) | **状态**: `已完成 (V3)`
- **入口文件**: `audit_openproject.py` | **独立评审**: `1 名`

## 概述

面向自托管企业项目管理平台 OpenProject 的离线 `.env` 安全审计 CLI，覆盖 SECRET_KEY_BASE 弱密钥、HTTPS 禁用、HSTS 缺失、DATABASE_URL 明文/禁 SSL（基于 parse_qs 精确解析 sslmode）及无密码数据库连接、公开注册与不安全会话 Cookie 策略。

## 真实需求证据

OpenProject 官方 Docker 安装文档明确警示生产部署必须生成高熵 `SECRET_KEY_BASE` 并强制 `OPENPROJECT_HTTPS=true` 与 `OPENPROJECT_HSTS=true`，但大量自托管用户在反向代理部署中遗漏 HTTPS/HSTS 与 PostgreSQL `sslmode` 加固。

## 验证与 V3 迭代记录

- **实测验证**: python3 audit_openproject.py --self-test -> OPENPROJECT SELF-TEST PASS: insecure=7, hardened=0。
- **V3 修复与复验**: 根据独立评审修复：完善 parse_env 单引号与行内注释解析、改用 urllib.parse.parse_qs 精确校验 DATABASE_URL 的 sslmode 生效值，并新增空/缺失数据库密码告警，复验通过（insecure=7, hardened=0）。

## 参考来源

- [OpenProject Official Documentation — Docker Installation & Environment Variables](https://www.openproject.org/docs/installation-and-operations/installation/docker/)
- [OpenProject System Settings & Security Configuration Guide](https://www.openproject.org/docs/installation-and-operations/configuration/environment/)
- [OWASP Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html)
