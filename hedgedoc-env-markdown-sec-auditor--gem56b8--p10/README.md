# HedgeDoc 自托管协作 Markdown 服务 .env 安全配置审计器

- **项目 ID**：`hedgedoc-env-markdown-sec-auditor--gem56b8--p10`
- **批次号**：`20261231-gem-56b8`（槽位 `P10`）
- **分类**：C · 自托管配置与协议安全离线审计工具
- **入口文件**：`audit_hedgedoc.py`
- **状态**：已完成（V3，独立评审 1 份）

## 项目摘要

零依赖 Python CLI，离线审计 HedgeDoc .env 的 8 类安全配置（弱 CMD_SESSION_SECRET、匿名创建编辑、FreeURL 任意路径、未启用 SSL、开放邮箱注册、禁用 CSP、弱数据库密码及远程库 sslmode=disable），自测通过（7/0）。

## 真实需求证据

HedgeDoc 官方安全配置指南明确提示默认开启匿名编辑（CMD_ALLOW_ANONYMOUS）、开放邮箱注册、未启用 HTTPS（CMD_PROTOCOL_USESSL）、关闭 CSP 与弱会话/数据库密钥是自托管实例高频安全问题。

## V0–V3 迭代记录

- **V0**：完成历史 880 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 1 名独立只读评审员代码与结果审查。
- **V3**：采纳独立评审员 B 意见：补充远程 CMD_DB_URL 的 sslmode=disable 检测、为 urlparse 增加异常保护并规范 export 空白解析，自测通过（7/0）。

## 权威参照（≥ 3 项）

- [HedgeDoc Documentation — Configuration & Environment Variables](https://docs.hedgedoc.org/configuration/)
- [HedgeDoc Documentation — Reverse Proxy & HTTPS Security](https://docs.hedgedoc.org/guides/reverse-proxy/)
- [OWASP Content Security Policy Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html)
