# LubeLogger `.env` 车辆维护平台安全配置审计器

- **项目编号**：`P05` / `lubelogger-env-vehicle-sec-auditor--gem85h0--p05`
- **所属批次**：`20270101-gem-85h0`（独立工作分支 `batch/20270101-gem-85h0`）
- **类别**：`C`（真实需求安全/工程工具）
- **入口文件**：`lubelogger_env_auditor.py`
- **独立评审数**：1

## 简介

面向自托管车辆维护记录系统 LubeLogger 的零依赖 `.env` 离线安全审计工具，覆盖 9 条规则（LL001–LL009）：鉴权开关、弱根口令、PostgreSQL 连接串键值解析（SSL Mode/弱口令）、开放注册、明文 HTTP 域名、高危上传扩展名、OIDC 与 SMTP TLS。

## 迭代与复验记录（V0–V3）

- **V0**：完成立项登记、历史零重叠查重与最小原型骨架。
- **V1**：实现完整功能并执行自动化自测 / 12 种子可复现实验。
- **V2**：完成 1 名独立评审审查并定位边界缺陷。
- **V3**：采纳 Reviewer-B 意见：改用键值分段解析 POSTGRES_CONNECTION（修复带空格 Password = postgres; SSL Mode = Disable 绕过）、LL007 扩展名统一去前导点、清理弱口令词表并加入 >=20 字符高熵豁免；复测 vuln_findings=9, hardened_score=100。

## 权威参照

- [LubeLogger Official Documentation — Configuration & Environment Variables](https://docs.lubelogger.com/)
- [LubeLogger GitHub Repository](https://github.com/hargata/lubelogger)
- [OWASP Configuration & Secret Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
