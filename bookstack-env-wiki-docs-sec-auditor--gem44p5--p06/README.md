# BookStack 团队文档库 .env 生产安全配置审计器

- **项目编号**：`bookstack-env-wiki-docs-sec-auditor--gem44p5--p06`（Batch `20261231-gem-44p5` / `P06`）
- **分类**：C — 安全审计与协议诊断工程工具（含真实需求证据）
- **入口文件**：`audit_bookstack.py`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

针对 BookStack Laravel .env 的离线安全审计工具，检测 APP_DEBUG=true、弱/非法 base64 32 字节 APP_KEY、明文 APP_URL、通配 ALLOWED_IFRAME_HOSTS、不安全会话 Cookie 与明文邮件/SSRF 风险。

## 真实需求证据

BookStack 企业与团队知识库在升级或 Docker 迁移时高频出现 APP_DEBUG 遗留开启、ALLOWED_IFRAME_HOSTS 设为 '*' 放开任意内嵌、或 APP_KEY 长度/编码不合规等高危配置缺陷（参见 BookStack 官方安全加固手册）。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 688 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #2 意见升级行内注释/配对引号解析与 urlparse IPv6 环回判断，新增 ALLOWED_IFRAME_HOSTS 空白分词通配符 '*' 精确检测，以及 base64.b64decode(validate=True) 严格 32 字节 APP_KEY 校验（--self-test PASS: vuln=7, hardened=0）。

## 权威参考（≥3）

- [BookStack Official Docs: Security & Configuration](https://www.bookstackapp.com/docs/admin/security/)
- [BookStack Official Docs: Full Configuration Reference](https://www.bookstackapp.com/docs/admin/other-config/)
- [OWASP Cryptographic Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html)
