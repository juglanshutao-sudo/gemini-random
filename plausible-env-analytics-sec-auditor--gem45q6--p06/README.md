# Plausible Analytics 隐私分析平台 .env 生产安全配置审计器

- **项目编号**：`plausible-env-analytics-sec-auditor--gem45q6--p06`（Batch `20261231-gem-45q6` / `P06`）
- **分类**：C — 安全审计与协议诊断工程工具（含真实需求证据）
- **入口文件**：`audit_plausible.py`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

针对自托管 Plausible Analytics 的 .env 离线安全审计器，检测短/低熵 SECRET_KEY_BASE（≥64 字符）与 TOTP_VAULT_KEY、明文 BASE_URL、开放注册、弱 Postgres/ClickHouse 口令与明文 ClickHouse/SMTP 传输。

## 真实需求证据

Plausible 自托管部署常因未将 DISABLE_REGISTRATION 设为 invite_only/true、沿用示例 SECRET_KEY_BASE 或以明文 HTTP 连接远程 ClickHouse 引发未授权注册与会话伪造风险（参见 Plausible 官方自托管文档）。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 704 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #2 发现升级状态机 .env 解析器与 unquote/IPv4-mapped IPv6 校验，为 CLICKHOUSE_DATABASE_URL 补充非回环明文 http:// 告警，并将 SMTP_HOST_SSL_ENABLED 兼容 true/1/yes 消除假阳性（--self-test PASS: vuln=7, hardened=0）。

## 权威参考（≥3）

- [Plausible Official Docs: Self-Hosting Configuration](https://plausible.io/docs/self-hosting-configuration)
- [Plausible Community Edition Docker Deployment Guide](https://github.com/plausible/community-edition)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
