# P05 — Taiga 自托管敏捷项目管理 `.env` 安全配置审计器

- **项目 ID**: `taiga-env-agile-sec-auditor--gem87j2--p05`
- **批次**: `20270101-gem-87j2` | **分类**: `C` (真实运维需求与离线安全审计工具) | **状态**: `已完成 (V3)`
- **入口文件**: `audit_taiga.py` | **独立评审**: `1 名`

## 概述

面向自托管开源敏捷项目管理平台 Taiga 的零依赖离线 `.env` 安全审计 CLI，检测默认/弱 SECRET_KEY、公网明文 HTTP 暴露、开放注册、弱数据库/RabbitMQ 凭据、DEBUG 调试模式及危险 CORS/CSRF 配置。

## 真实需求证据

Taiga 官方 Docker 部署指南（taiga-docker）明确要求生产环境替换示例 `.env` 中的默认 `SECRET_KEY`、`POSTGRES_PASSWORD`、`RABBITMQ_PASS` 与 `TAIGA_SCHEME=http`；社区部署工单中因直接沿用官方模板导致未授权注册、弱密钥与明文传输的问题高频出现。

## 验证与 V3 迭代记录

- **实测验证**: python3 audit_taiga.py --self-test -> TAIGA SELF-TEST PASS: insecure=7, hardened=0。
- **V3 修复与复验**: 根据独立评审修复：完善 parse_env 单引号字面量与未加引号行内 # 注释解析、移除未使用的 urlparse 导入、修复带方括号 IPv6 [::1]:9000 域名提取、补充 yes/on/no/off 布尔值解析并通过自测（insecure=7, hardened=0）。

## 参考来源

- [Taiga Official Documentation — Production Setup with Docker](https://docs.taiga.io/setup-production.html)
- [Taiga Docker Repository — Official Environment Variables](https://github.com/taigaio/taiga-docker)
- [OWASP Configuration & Deployment Management Cheat Sheet](https://cheatsheetseries.owasp.org/)
