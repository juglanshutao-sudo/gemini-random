# Standard Notes 自托管同步服务 .env 静态安全配置审计器

- **项目编号**：`standardnotes-env-sync-sec-auditor--gem80c5--p06`（批次 `20270101-gem-80c5` / 槽位 `P06`）
- **类别**：Category C | **探索项目**：否 | **真实需求证据**：是 | **独立评审数**：1
- **入口文件**：`audit_standardnotes.py`

## 项目简介
零依赖 Python CLI 静态安全审计器，覆盖 7 条 Standard Notes 自托管 .env 安全规则（STN-001~007），核查弱默认 JWT/Valet 密钥、偶数长度十六进制加密密钥、明文 HTTP 公网地址及开放注册。

## 真实需求证据
Standard Notes 自托管同步服务器依赖大量 .env 密钥（AUTH_JWT_SECRET、VALET_TOKEN_SECRET、ENCRYPTION_SERVER_KEY 等）；默认示例密钥、短/非偶数长度十六进制密钥、HTTP 公网 URL 及开放注册是自托管笔记服务最突出的安全事故根因。

## V0–V3 迭代与复验记录
- **V0**：完成立项登记、需求/文献对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并完成首轮自动化测试与基准运行。
- **V2**：组织独立子智能体评审（共 1 名评审员）。
- **V3**：Reviewer-B 审阅结论 PASS_WITH_MINOR → V3 已修复 PUBLIC_FILES_SERVER_URL/PUBLIC_URL 回退逻辑并强制检查十六进制加密密钥为偶数长度，自测全过（insecure=7, hardened=0）。

## 权威参照（≥ 3 项）
- [Standard Notes Self-Hosting Documentation](https://standardnotes.com/help/self-hosting/getting-started)
- [Standard Notes Standalone Server Repository](https://github.com/standardnotes/standalone)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
