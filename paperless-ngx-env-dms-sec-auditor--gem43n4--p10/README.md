# Paperless-ngx 文档管理系统 .env 安全审计器

- **项目编号**：`paperless-ngx-env-dms-sec-auditor--gem43n4--p10`（Batch `20261231-gem-43n4` / `P10`）
- **分类**：C — 安全审计与协议诊断工程工具（含真实需求证据）
- **入口文件**：`audit_paperless.py`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

面向自托管电子档案系统 Paperless-ngx 的 .env 配置离线审计器，覆盖 PAPERLESS_SECRET_KEY、DEBUG 模式、CORS/ALLOWED_HOSTS 通配、明文 URL、OCR/Redis 凭据等 8 项规则。

## 真实需求证据

Paperless-ngx 存储个人与企业扫描税务/合同文档，配置 PAPERLESS_ALLOWED_HOSTS=* 或通配 CORS 列表会导致 Host 头注入与敏感文档跨站泄露。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 672 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #2 建议支持剥离 export 前缀、对 PAPERLESS_CORS_ALLOWED_HOSTS 按逗号拆分逐项检查通配符，并新增 PL-008 规则检测 PAPERLESS_ALLOWED_HOSTS=*，--self-test 全通过。

## 权威参考（≥3）

- [Paperless-ngx Official Configuration Documentation](https://docs.paperless-ngx.com/configuration/)
- [Django Deployment Checklist: ALLOWED_HOSTS & SECRET_KEY](https://docs.djangoproject.com/en/stable/howto/deployment/checklist/)
- [OWASP Configuration Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Configuration_Cheat_Sheet.html)
