# Authentik .env 身份提供商安全配置审计器

- **项目 ID**：`authentik-env-idp-sec-auditor--gem41k8--p06`
- **批次**：`20261231-gem-41k8`（槽位 `P06`）
- **分类**：C — 真实需求安全审计与协议诊断工具
- **入口文件**：`audit_authentik.py`
- **独立评审数**：1
## 简介

针对自托管 Authentik IdP 的 .env 静态安全审计工具，检测缺失或弱 AUTHENTIK_SECRET_KEY、硬编码 PostgreSQL 凭据、关闭 TLS 校验、开发调试/trace 日志与异常遥测暴露。

## 真实需求证据

Authentik 官方部署文档明确支持 file:// 与 env:// 密钥引用，并警告弱 SECRET_KEY 或错误暴露的调试日志会直接危及 SSO/OIDC 令牌签名安全。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、权威参照调研与 `lab/coordination` 登记。
- **V1**：完成 `audit_authentik.py` 核心实现与自动化测试/基准实验。
- **V2**：完成 1 名独立只读评审员代码/安全/统计审计。
- **V3**：V2 独立评审发现 file:// 密钥 URI 误报（MAJOR）与漏检 trace 日志（MINOR）；V3 新增 is_secret_ref 支持 file:// 与 env://，并将 AUTHENTIK_LOG_LEVEL 扩展至 debug/trace，对抗回归与 --self-test 全通过。

## 权威参照

- [Authentik Docs — Configuration & Environment Variables](https://docs.goauthentik.io/docs/installation/configuration)
- [Authentik Docs — Docker Compose Installation](https://docs.goauthentik.io/docs/install-config/install/docker-compose)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
