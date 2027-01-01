# Pocket ID (.env) OIDC 与 Passkey 生产配置安全审计器

- **项目 ID**：`pocketid-env-oidc-passkey-sec-auditor--gem104b1--p05`
- **批次 / 槽位**：`20270102-gem-104b1` / `P05`
- **分类**：C · 安全配置审计与协议调试
- **入口文件**：`audit_pocketid.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：1

## 项目简介

零依赖 Python CLI 审计器，覆盖 PID-001 至 PID-011 共 11 项 Pocket ID 生产安全基线（HTTPS/netloc、ENCRYPTION_KEY 熵值、PostgreSQL sslmode、LDAP TLS、公开注册与 TRUST_PROXY 边界）；V3 加强 PID-001 netloc 校验与 PID-007 大小写无关前缀检测。

## 真实需求证据

自托管身份认证组件 Pocket ID（OIDC + WebAuthn Passkey）在生产部署中频繁出现非 HTTPS APP_URL、弱 ENCRYPTION_KEY、PostgreSQL sslmode 未强制 TLS、LDAP_SKIP_CERT_VERIFY=true 与公开注册开放等高危误配（对应 Pocket ID 官方生产安全配置文档与社区 Issue 常见故障）。

## V0–V3 迭代与评审修复记录

- **V0**：完成全历史 1,648 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**：完成核心源码、自动化校验脚本与基准实验。
- **V2 独立评审**：独立评审 B（MINOR_FIX）：指出 PID-001 仅检 scheme 未检 netloc（如 https:// 空主机），且 PID-007 未对 APP_URL 做 strip().lower() 处理。
- **V3 修复与复验**：在 PID-001 强制要求 u.scheme.lower() == 'https' 且 u.netloc 非空，在 PID-007 使用 app_url.strip().lower().startswith('https://')，自测 11 项不安全配置检出、安全基线 100/100。

## 权威参照（≥3）

- [Pocket ID Official Documentation — Environment Variables & Security](https://pocket-id.org/docs/configuration/environment-variables)
- [W3C WebAuthn Level 2 — Secure Contexts & RP ID Requirements](https://www.w3.org/TR/webauthn-2/)
- [OWASP OAuth 2.0 & OpenID Connect Security Cheat Sheet](https://cheatsheetseries.owasp.org/)
