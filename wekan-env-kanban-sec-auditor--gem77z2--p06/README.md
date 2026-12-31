# Wekan .env 自托管看板平台配置安全审计器

- **项目 ID**：`wekan-env-kanban-sec-auditor--gem77z2--p06`
- **所属批次**：`20270101-gem-77z2`（槽位 `P06`）
- **类别**：`C` — 自托管与DevSecOps配置安全审计
- **属性标签**：真实需求证据
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

离线扫描 Wekan 开源看板 `.env` 环境变量的安全审计器（WEK-001~WEK-012），覆盖 `MONGO_URL` 弱/空凭据与非 TLS、明文 `ROOT_URL`、开放公网注册、API 令牌泄露、浏览器策略与 OAuth2/LDAP 明文传输风险。

## 真实需求证据

Wekan 自托管实例在公网暴露时高频出现 `MONGO_URL` 缺少鉴权或 TLS、`ROOT_URL=http://` 导致会话 Cookie 降级以及默认允许匿名用户自由注册等问题。

## V0–V3 迭代记录

- **V0**：需求立项、架构设计与参照调研
- **V1**：核心功能/实验脚本与可视化原型实现
- **V2**：自动化单测/12种子基准实验、图表检查与独立评审
- **V3**：响应独立评审 Minor 建议：升级引号感知 `.env` 解析器与转义处理，收紧 `is_loopback_host` 空主机校验，复验自测 `bad=8 good=100` 全部通过。

## 权威参照（≥ 3）

- [Wekan Official Environment Variables & Docker Configuration](https://github.com/wekan/wekan/wiki/Settings)
- [MongoDB Security Checklist (TLS & SCRAM Authentication)](https://www.mongodb.com/docs/manual/administration/security-checklist/)
- [OWASP Configuration & Secret Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
