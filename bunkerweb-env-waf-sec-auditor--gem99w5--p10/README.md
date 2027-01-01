# BunkerWeb (.env) 开源 WAF 环境变量离线安全审计器

- **项目 ID**：`bunkerweb-env-waf-sec-auditor--gem99w5--p10`
- **批次 / 槽位**：`20270102-gem-99w5` / `P10`
- **类别**：C（工程安全审计与离线调试）
- **入口文件**：`bunkerweb_audit.py`
- **配额属性**：探索研发=否 · 真实需求证据=是 · 独立评审=1 人次
- **当前状态**：`已完成 (V3)`

## 简介

零依赖 Python CLI 离线审计 BunkerWeb WAF `.env` 配置，覆盖 ModSecurity 关闭、异常阈值过高、自动 TLS 禁用、管理界面公网暴露与宽松白名单/HTTP 方法等 13 项策略缺陷。

## V3 评审修复与验证记录

应用 Reviewer-B 评审修复：升级 `re.split(r"[|,\s]+", methods)` 多分隔符方法切分、加固非空 `API_WHITELIST_IP` 检测与引号转义注释解析；自测输出 `BUNKERWEB_SELF_TEST_PASS: insecure_findings=13, secure_findings=0`。

## 真实权威参照

- [BunkerWeb Official Documentation: Security Settings](https://docs.bunkerweb.io/latest/settings/)
- [OWASP ModSecurity Core Rule Set (CRS)](https://coreruleset.org/docs/)
- [OWASP Web Application Firewall Guidance](https://owasp.org/www-community/Web_Application_Firewall)
