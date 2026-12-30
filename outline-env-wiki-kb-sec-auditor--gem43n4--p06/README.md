# Outline 团队知识库 .env 生产安全配置审计器

- **项目编号**：`outline-env-wiki-kb-sec-auditor--gem43n4--p06`（Batch `20261231-gem-43n4` / `P06`）
- **分类**：C — 安全审计与协议诊断工程工具（含真实需求证据）
- **入口文件**：`audit_outline.py`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

针对开源团队知识库 Outline 的 .env 环境变量离线审计工具，检测弱 SECRET_KEY/UTILS_SECRET、明文 HTTP URL、禁用的 PGSSLMODE、宽松 CSP/CORS 与低熵密钥。

## 真实需求证据

自部署 Outline 团队知识库时常因复制示例 .env 导致 PGSSLMODE=disable/prefer、低熵 SECRET_KEY 或明文 URL 上线，引发会话伪造与数据库链路降级风险。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 672 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #2 建议支持剥离 export 前缀、将 PGSSLMODE=disable/allow/prefer 均纳入告警，并增加 len(set(v))<8 低熵检测，--self-test 复验通过。

## 权威参考（≥3）

- [Outline Official Self-Hosting Environment Variables](https://docs.getoutline.com/s/hosting/doc/local-development-5hEhFRXow7)
- [PostgreSQL Documentation: SSL Support (sslmode)](https://www.postgresql.org/docs/current/libpq-ssl.html)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
