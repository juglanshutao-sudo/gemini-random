# Directus .env 无头 CMS 安全配置审计器

- **项目编号**：`directus-env-headless-cms-sec-auditor--gem42m9--p06`（批次 `20261231-gem-42m9` / 槽位 `P06`）
- **分类**：`C` — 真实运维安全与Web协议审计工具
- **入口文件**：`audit_directus.py`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：是

## 项目简介

审计 Directus 无头 CMS 生产部署 .env 文件，覆盖弱 SECRET、明文 ADMIN_PASSWORD/DB_PASSWORD、通配 CORS_ORIGIN 与不安全 Cookie 策略。

## V0–V3 迭代与评审修复记录

- **V0**：历史全库 656 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成可运行实现、单元测试/数值验证与基准实验。
- **V2**：接受 1 名独立只读子智能体评审。
- **V3**：根据 Reviewer #2 意见扩展弱 SECRET 占位符黑名单（补充 directus/password/admin）。

## 权威参考资料

- [Directus Docs — Environment Variables Reference](https://docs.directus.io/self-hosted/config-options.html)
- [Directus Security Advisories & Hardening](https://docs.directus.io/self-hosted/security.html)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
