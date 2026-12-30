# Ghost CMS config.production.json 生产安全配置审计器

- **项目编号**：`ghost-config-json-cms-sec-auditor--gem44p5--p10`（Batch `20261231-gem-44p5` / `P10`）
- **分类**：C — 安全审计与协议诊断工程工具（含真实需求证据）
- **入口文件**：`audit_ghost.py`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

面向自托管 Ghost 博客与出版平台的 config.production.json 离线安全审计器，检测明文站点/管理后台 URL、0.0.0.0 / :: 暴露、未启 SSL 或 rejectUnauthorized=false、弱数据库口令及敏感邮件配置。

## 真实需求证据

自托管 Ghost 站点在 Nginx/Caddy 反向代理与托管 MySQL 对接中频繁出现 server.host 暴露 0.0.0.0、database.connection.ssl.rejectUnauthorized 设为 false 或明文 admin.url 导致后台凭证与数据库链路暴露。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 688 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #2 建议增强 urlparse scheme/IPv6/hostname 校验、加入 isinstance 类型防护抵御畸形 JSON 字段、使用 ipaddress.is_unspecified 识别 0:0:0:0:0:0:0:0，并完善 ssl=false/'false'/rejectUnauthorized=false 检测（--self-test PASS: vuln=7, hardened=0）。

## 权威参考（≥3）

- [Ghost Official Docs: Configuration Options](https://ghost.org/docs/config/)
- [Ghost Official Docs: Security & Production Hardening](https://ghost.org/docs/security/)
- [OWASP Node.js Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Nodejs_Security_Cheat_Sheet.html)
