# PostHog 自托管产品分析平台 .env 生产安全配置审计器

- **项目编号**：`posthog-env-analytics-sec-auditor--gem49u1--p05`（批次 `20261231-gem-49u1` · 槽位 `P05`）
- **类别**：C · 真实需求安全配置审计与协议调试
- **入口文件**：`audit_posthog.py`
- **当前状态**：已完成（V3） · 独立评审数：1

## 简介
面向 PostHog 自托管部署的 10 项生产 .env 安全审计器（覆盖 SECRET_KEY、DEBUG、DATABASE_URL 强密码与 sslmode 白名单、REDIS rediss://、IS_BEHIND_PROXY、SITE_URL HTTPS 等）。

## 真实需求证据
PostHog 自托管文档明确要求生产环境更换默认 SECRET_KEY、关闭 DEBUG、强制 PostgreSQL TLS (sslmode=require) 与 Redis 鉴权加密，社区频繁出现因 sslmode=prefer 降级或弱密钥导致的数据泄露风险。

## V3 评审修复与验证记录
按评审员 #2 意见升级 PH-006 为 parse_qs 严格 sslmode 白名单（拦截 prefer/allow 降级）并修复自测 URL 中 %23 密码编码，--self-test 全通过。

## 权威参照
- [PostHog Self-Host Environment Variables](https://posthog.com/docs/self-host/configure/environment-variables)
- [PostHog Securing Your Instance](https://posthog.com/docs/self-host/configure/securing-posthog)
- [OWASP Configuration Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Configuration_Management_Cheat_Sheet.html)
