# Activepieces 开源自动化工作流 .env 生产安全配置审计 CLI

- **批次 / 槽位**：`20261231-gem-51w3` / `P10`
- **类别**：C · 真实需求安全配置审计与协议调试
- **状态**：已完成（V3）
- **独立评审数**：1
- **入口文件**：`audit_activepieces.py`

## 简介
面向自托管 Activepieces 的离线 .env 安全审计工具，核查 AP_ENCRYPTION_KEY、AP_JWT_SECRET、HTTPS 前端、PostgreSQL/Redis TLS 与强口令、AP_EXECUTION_MODE 沙箱执行白名单及注册/遥测配置。

## V3 独立评审修复与复验
修复独立评审 #2 检出的 [HIGH] 缺陷：将 APCS-007 由 UNSANDBOXED 黑名单改为 (SANDBOXED, SANDBOX_CODE_ONLY) 严格白名单，拦截缺失或拼写错误配置。

## 权威参照
- [Activepieces Docs — Environment Variables & Sandboxing](https://www.activepieces.com/docs/install/configuration/environment-variables)
- [OWASP Docker & Sandbox Isolation Best Practices](https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
