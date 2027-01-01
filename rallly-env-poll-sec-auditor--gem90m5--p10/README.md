# Rallly 自建日程投票平台 `.env` 离线安全配置审计器

- **项目编号**：`rallly-env-poll-sec-auditor--gem90m5--p10`（批次 `20270101-gem-90m5` · 槽位 `P10`）
- **分类**：C · 工程安全/开发运维实用工具
- **配额标签**：真实需求证据
- **入口文件**：`audit_rallly.py`
- **当前状态**：已完成（V3，独立评审 1 次）

## 简介

面向开源自建日程投票工具 Rallly 的 `.env` 离线安全配置审计 CLI，检出低熵 SECRET_PASSWORD、明文 NEXT_PUBLIC_BASE_URL、无 SSL/弱口令 PostgreSQL DATABASE_URL、明文 SMTP 及未限制 ALLOWED_EMAILS（RAL-01..07）。

## 真实需求证据

Rallly 常作为 Doodle 的自建开源替代部署于团队内网或公网，未配置 ALLOWED_EMAILS 与弱 SECRET_PASSWORD 会导致未授权建投票与 SMTP 垃圾信中继风险。

## 迭代与独立评审修复（V0 → V3）

- **V0**：去重立项、收集 ≥3 个真实权威参照并确定验证指标。
- **V1**：实现完整程序/实验脚本并运行初始测试与基准采集。
- **V2**：完成 1 份独立评审核查。
- **V3**：根据独立评审扩展 RAL-03 接受 `sslmode=verify-ca`，并修正自测安全样本中未转义的 `@` 字符（避免 URI 歧义），自测 vuln_score=0 (7 findings), safe_score=100。

## 权威参照

- [Rallly Self-Hosting Environment Variables Documentation](https://support.rallly.co/self-hosting/environment-variables)
- [Rallly Official GitHub Repository](https://github.com/lukevella/rallly)
- [PostgreSQL Documentation — libpq SSL Support (sslmode)](https://www.postgresql.org/docs/current/libpq-ssl.html)
