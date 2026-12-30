# Rocket.Chat 自托管团队协作平台 .env 生产安全配置审计器

- **项目编号**：`rocketchat-env-teamchat-sec-auditor--gem45q6--p10`（Batch `20261231-gem-45q6` / `P10`）
- **分类**：C — 安全审计与协议诊断工程工具（含真实需求证据）
- **入口文件**：`audit_rocketchat.py`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

面向自托管 Rocket.Chat 实例的 .env 离线安全审计 CLI，检测明文 ROOT_URL、未认证/弱口令 MONGO_URL、弱初始 ADMIN_PASS、0.0.0.0/:: 绑定、明文 smtp:// MAIL_URL、公开自助注册与禁用 TLS 校验。

## 真实需求证据

自托管 Rocket.Chat 在 Docker Compose 部署中常遗漏 MongoDB 鉴权、明文 smtp:// 邮件凭据或保留公开注册开关，导致团队内部消息库面临未授权访问与凭据窃取风险。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 704 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #2 发现升级状态机 .env 解析器、unquote 密码解码与 IPv4-mapped IPv6 支持，并对 RC-005/RC-006/RC-007 统一执行 .strip().lower() 封堵引号内尾部空格与行内注释绕过（--self-test PASS: vuln=7, hardened=0）。

## 权威参考（≥3）

- [Rocket.Chat Official Docs: Environment Variables](https://docs.rocket.chat/docs/environment-variables)
- [Rocket.Chat Official Docs: Security & Deployment Hardening](https://docs.rocket.chat/docs/deploy-with-docker-docker-compose)
- [OWASP Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html)
