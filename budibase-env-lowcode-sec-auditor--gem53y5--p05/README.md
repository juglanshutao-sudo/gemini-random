# Budibase 自托管低代码平台 .env 安全审计器

- **项目编号**：`budibase-env-lowcode-sec-auditor--gem53y5--p05`（P05 / 批次 `20261231-gem-53y5`）
- **分类**：C · 真实需求驱动的工程安全审计与协议调试
- **入口文件**：`audit_budibase.py`
- **独立评审数**：1

## 项目摘要

针对自托管 Budibase .env 的离线 CLI 安全审计器，覆盖核心密钥熵值、CouchDB/MinIO/Redis 认证与传输加密、HTTPS 公网地址、Cookie 域通配与 TLS 校验禁用检测（self-test 9/0）。

## 真实需求证据

自托管低代码平台 Budibase 官方 Docker Compose 文档频繁出现默认 JWT_SECRET/API_ENCRYPTION_KEY、弱 CouchDB/MinIO/Redis 口令、未启用 HTTPS 及通配 COOKIE_DOMAIN 等生产误配工单。

## 迭代记录（V0—V3）

1. **V0**：完成历史 832 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值实验验证。
3. **V2**：组织 1 名独立只读评审员审查代码、边界条件与统计公平性。
4. **V3**：采纳独立评审员 B 意见：将 0.0.0.0 移出回环白名单、修复 COUCH_DB_URL 与 COUCH_DB_PASSWORD 联合判定逻辑、补齐外部 CouchDB/Redis TLS 检查并清理冗余变量，重跑 --self-test 全通过（9/0）。

## 权威参照（≥ 3 项）

- [Budibase Official Docs — Self-Host Environment Variables](https://docs.budibase.com/docs/environment-variables)
- [Budibase GitHub Repository — Hosting & Security](https://github.com/Budibase/budibase)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
