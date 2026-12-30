# Chatwoot 开源客服平台 .env 生产安全配置审计 CLI

- **批次 / 槽位**：`20261231-gem-50v2` / `P10`
- **类别**：C · 真实需求安全配置审计与协议调试
- **状态**：已完成（V3）
- **独立评审数**：1
- **入口文件**：`audit_chatwoot.py`

## 简介
面向自托管 Chatwoot 客服平台的离线 .env 安全审计工具，核查 SECRET_KEY_BASE（>=64 位）、RAILS_ENV、FORCE_SSL、FRONTEND_URL、PostgreSQL sslmode 白名单、Redis TLS/强口令、公开注册开关及 ActiveRecord Encryption 全套 3 项密钥。

## V3 独立评审修复与复验
扩展 CW-009 同时核查 PRIMARY_KEY、DETERMINISTIC_KEY 与 KEY_DERIVATION_SALT 三套加密密钥，补齐 Redis URL 密码解码与弱口令检测并移除死代码。

## 权威参照
- [Chatwoot Documentation — Environment Variables](https://www.chatwoot.com/docs/self-hosted/configuration/environment-variables)
- [Ruby on Rails Guides — Active Record Encryption](https://guides.rubyonrails.org/active_record_encryption.html)
- [OWASP Ruby on Rails Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Ruby_on_Rails_Cheat_Sheet.html)
