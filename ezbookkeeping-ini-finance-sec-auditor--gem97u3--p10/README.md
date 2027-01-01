# ezBookkeeping (app.ini) 自托管个人财务系统离线安全审计器

- **项目编号**：`ezbookkeeping-ini-finance-sec-auditor--gem97u3--p10`
- **所属批次**：`20270101-gem-97u3`（槽位 `P10`，分类 `C` · 真实生态配置与协议离线安全审计工具）
- **入口文件**：`auditor.py`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：是
- **当前状态**：`V3 已完成`

## 核心摘要

面向真实自托管个人记账系统 ezBookkeeping app.ini 的离线安全审计工具，覆盖 EZ-001~EZ-008（弱 JWT secret_key、公网开放注册、明文 HTTP 非环回暴露、弱数据库密码、远端 DB 弱 ssl_mode、关闭 2FA、超长 JWT 有效期与 debug 日志）。

## V0—V3 迭代记录

- **V0**：完成全历史 1,536 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行真实单元测试/基准实验。
- **V2**：完成 1 名独立只读子智能体逐行代码与实验复现评审。
- **V3**：响应独立评审（B）：新增引号感知与空白前缀行内注释剥离（保留含 '#' 的强密码）；EZ-003 剥离 http_addr 端口号；EZ-005 改为精确环回主机匹配并检出 disable/allow/prefer 弱 SSL 模式；自测全通过（高危 0 分/8 项，加固 100 分/0 项）。

## 权威参照（≥ 3 项）

- [mayswind/ezbookkeeping Official Configuration Guide (app.ini)](https://ezbookkeeping.mayswind.net/configuration)
- [OWASP JSON Web Token Cheat Sheet for Java/Go Services](https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_for_Java_Cheat_Sheet.html)
- [PostgreSQL Documentation — SSL Support & sslmode Protection Levels](https://www.postgresql.org/docs/current/libpq-ssl.html)
