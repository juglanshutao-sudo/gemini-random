# Ory Kratos (kratos.yml) 身份认证引擎离线安全审计器

- **项目 ID**：`kratos-yaml-ory-auth-sec-auditor--gem99w5--p07`
- **批次 / 槽位**：`20270102-gem-99w5` / `P07`
- **类别**：C（工程安全审计与离线调试）
- **入口文件**：`kratos_audit.py`
- **配额属性**：探索研发=否 · 真实需求证据=是 · 独立评审=1 人次
- **当前状态**：`已完成 (V3)`

## 简介

零依赖 Python CLI 离线审计 Ory Kratos 配置文件，覆盖硬编码 Cookie/Cipher 密钥、不安全 DSN/SMTP 明文凭据、CORS 通配符、禁用密码泄露检查与开发模式暴露等 13 项风险。

## V3 评审修复与验证记录

应用 Reviewer-B 评审修复：支持行内 YAML `[...]` 数组解析、`smtp://` 明文连接检测及非法 `dsn` `ValueError` 安全告警；自测输出 `KRATOS_SELF_TEST_PASS: insecure_findings=13, secure_findings=0`。

## 真实权威参照

- [Ory Kratos Documentation: Configuration Reference](https://www.ory.sh/docs/kratos/reference/configuration)
- [Ory Kratos Security & Production Hardening Guide](https://www.ory.sh/docs/kratos/guides/production)
- [OWASP Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)
