# Actual Budget 自托管记账服务 config.json/.env 安全审计器

- **项目 ID**：`actual-budget-config-sec-auditor--gem56b8--p05`
- **批次号**：`20261231-gem-56b8`（槽位 `P05`）
- **分类**：C · 自托管配置与协议安全离线审计工具
- **入口文件**：`audit_actual_budget.py`
- **状态**：已完成（V3，独立评审 1 份）

## 项目摘要

零依赖 Python CLI，同时支持 Actual Budget 的 config.json（含数组与嵌套对象）与 .env 离线安全审计，覆盖 7 类核心风险（非回环无 HTTPS、通配代理、明文/弱密钥 OpenID、超大上传限制、无保护 Header 登录、生产 DEBUG）。

## 真实需求证据

Actual Budget 官方自托管文档与社区安全公告明确警告非回环无 TLS 暴露、trustedProxies 通配叠加 Header 认证绕过、明文 OpenID 发现地址/弱密钥及过高上传限制带来的安全与 DoS 风险。

## V0–V3 迭代记录

- **V0**：完成历史 880 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 1 名独立只读评审员代码与结果审查。
- **V3**：采纳独立评审员 B 的 FAIL 整改意见：彻底修复 JSON 数组型 trustedProxies 与 allowedLoginMethods 解析、要求 https 对象含非空 key/cert、支持嵌套 openId 对象、修正大小写不敏感 DEBUG 判定与转义引号/.env 制表符 export 解析，新增 JSON 回归自测全部通过（env=7, json=5, hardened=0）。

## 权威参照（≥ 3 项）

- [Actual Budget Documentation — Server Configuration & HTTPS](https://actualbudget.org/docs/config/)
- [Actual Budget Documentation — OpenID & Header Authentication](https://actualbudget.org/docs/config/oauth-auth)
- [OWASP Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)
