# Hoppscotch 开源 API 协作平台 .env 生产安全配置审计器

- **项目编号**：`hoppscotch-env-api-sec-auditor--gem49u1--p10`（批次 `20261231-gem-49u1` · 槽位 `P10`）
- **类别**：C · 真实需求安全配置审计与协议调试
- **入口文件**：`audit_hoppscotch.py`
- **当前状态**：已完成（V3） · 独立评审数：1

## 简介
面向 Hoppscotch 自托管实例的 9 项生产 .env 安全审计器（覆盖 JWT_SECRET、64 位十六进制 256-bit DATA_ENCRYPTION_KEY、密钥复用、sslmode 白名单、Secure Cookie 与逗号拆分 CORS）。

## 真实需求证据
Hoppscotch 自托管部署需严格配置 32 字节 DATA_ENCRYPTION_KEY、高熵 JWT_SECRET、ALLOW_SECURE_COOKIES=true、PostgreSQL TLS 及受限 WHITELISTED_ORIGINS，防止团队 API 密钥被明文泄露或跨站窃取。

## V3 评审修复与验证记录
按评审员 #2 意见修正 HOPP-002 强制 64 位 hex（完整 32 字节熵）、升级 sslmode 严格白名单与逗号拆分 origin 校验，--self-test 通过。

## 权威参照
- [Hoppscotch Self-Host Environment Variables](https://docs.hoppscotch.io/documentation/self-host/community-edition/prerequisites)
- [Hoppscotch GitHub (.env.example)](https://github.com/hoppscotch/hoppscotch)
- [OWASP API Security Top 10](https://owasp.org/API-Security/)
