# Plane 开源项目管理平台 .env 生产安全配置审计器

- **项目编号**：`plane-env-pm-sec-auditor--gem49u1--p06`（批次 `20261231-gem-49u1` · 槽位 `P06`）
- **类别**：C · 真实需求安全配置审计与协议调试
- **入口文件**：`audit_plane.py`
- **当前状态**：已完成（V3） · 独立评审数：1

## 简介
面向 Plane 开源项目管理平台的 9 项生产 .env 安全审计器（覆盖 SECRET_KEY、DEBUG、PostgreSQL sslmode 白名单、Redis TLS、S3/MinIO 密钥、按逗号拆分的 CORS 来源审计等）。

## 真实需求证据
Plane 自托管生产部署中常因保留示例 SECRET_KEY、CORS_ALLOWED_ORIGINS 混入通配符 * 或 PostgreSQL sslmode=prefer/disable 暴露项目工单与附件存储凭证。

## V3 评审修复与验证记录
按评审员 #2 意见修复 PLANE-008（拆分逗号列表捕获 https://a.com,* 绕过）与 PLANE-004（拦截 sslmode=prefer/allow），通过专项对抗测试。

## 权威参照
- [Plane Self-Hosting Environment Variables](https://docs.plane.so/self-hosting/methods/docker-compose)
- [Plane GitHub Repository (.env.example)](https://github.com/makeplane/plane)
- [OWASP CORS Security Guidance](https://cheatsheetseries.owasp.org/cheatsheets/HTML5_Security_Cheat_Sheet.html#cross-origin-resource-sharing)
