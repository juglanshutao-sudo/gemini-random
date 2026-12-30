# Cal.com 开源日程预约平台 .env 生产安全配置审计器

- **项目编号**：`calcom-env-scheduling-sec-auditor--gem44p5--p07`（Batch `20261231-gem-44p5` / `P07`）
- **分类**：C — 安全审计与协议诊断工程工具（含真实需求证据）
- **入口文件**：`audit_calcom.py`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

面向自托管 Cal.com 实例的 .env 离线安全审计器，覆盖 NEXTAUTH_SECRET 与 CALENDSO_ENCRYPTION_KEY 强度、NEXT_PUBLIC_WEBAPP_URL TLS、DATABASE_URL 弱口令及调试/遥测暴露规则。

## 真实需求证据

自托管 Cal.com 依赖多组高敏感环境变量（NEXTAUTH_SECRET、CALENDSO_ENCRYPTION_KEY、DATABASE_URL），社区部署中常见示例密钥未替换或明文 HTTP 回调地址导致会话伪造与日历凭据泄露。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 688 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #2 意见加固 .env 行内注释与引号解析、补充 urlparse ValueError 异常捕获及 IPv6 环回识别，并新增 DATABASE_URL 口令低熵检测规则（--self-test PASS: vuln=7, hardened=0）。

## 权威参考（≥3）

- [Cal.com Official Docs: Self-Hosting Environment Variables](https://cal.com/docs/self-hosting/installation)
- [NextAuth.js Documentation: Deployment & Security](https://next-auth.js.org/configuration/options#secret)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
