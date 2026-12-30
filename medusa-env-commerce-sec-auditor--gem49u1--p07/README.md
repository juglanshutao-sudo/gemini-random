# Medusa 开源无头电商引擎 .env 生产安全配置审计器

- **项目编号**：`medusa-env-commerce-sec-auditor--gem49u1--p07`（批次 `20261231-gem-49u1` · 槽位 `P07`）
- **类别**：C · 真实需求安全配置审计与协议调试
- **入口文件**：`audit_medusa.py`
- **当前状态**：已完成（V3） · 独立评审数：1

## 简介
面向 Medusa 无头电商平台的 10 项 .env 安全审计器，检测 JWT/Cookie 弱密钥与密钥复用、NODE_ENV、PostgreSQL sslmode 白名单、Redis TLS 与 STORE/ADMIN/AUTH_CORS 精确来源。

## 真实需求证据
Medusa v2 电商后端官方生产安全清单要求独立配置高熵 JWT_SECRET 与 COOKIE_SECRET、严格限制 STORE_CORS/ADMIN_CORS/AUTH_CORS 来源并启用 PostgreSQL/Redis 加密连接。

## V3 评审修复与验证记录
按评审员 #2 意见新增 AUTH_CORS 检查、改为按逗号拆分 origin 级校验并升级 sslmode 白名单，--self-test 全通过。

## 权威参照
- [Medusa Production Environment Variables](https://docs.medusajs.com/learn/configurations/environment-variables)
- [Medusa Security Best Practices](https://docs.medusajs.com/resources/deployment/general)
- [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
