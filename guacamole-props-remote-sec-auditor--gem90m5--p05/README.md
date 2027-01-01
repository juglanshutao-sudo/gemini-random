# Apache Guacamole `guacamole.properties` 远程桌面网关离线安全配置审计器

- **项目编号**：`guacamole-props-remote-sec-auditor--gem90m5--p05`（批次 `20270101-gem-90m5` · 槽位 `P05`）
- **分类**：C · 工程安全/开发运维实用工具
- **配额标签**：真实需求证据
- **入口文件**：`audit_guacamole.py`
- **当前状态**：已完成（V3，独立评审 1 次）

## 简介

面向自建 Apache Guacamole 远程桌面堡垒机的离线安全配置审计 CLI，检测 guacd-ssl 明文传输、多数据库弱口令、MySQL/PostgreSQL SSL 降级、LDAP 明文认证、缺失 MFA 及过长会话超时（9 项规则 GUAC-01..09）。

## 真实需求证据

自建企业/高校内网广泛使用 Apache Guacamole 作为无客户端 RDP/SSH 堡垒机，官方安全文档与社区 Issue 频繁出现 guacd-ssl 未开启、LDAP 明文绑定与数据库口令明文落盘等高危误配。

## 迭代与独立评审修复（V0 → V3）

- **V0**：去重立项、收集 ≥3 个真实权威参照并确定验证指标。
- **V1**：实现完整程序/实验脚本并运行初始测试与基准采集。
- **V2**：完成 1 份独立评审核查。
- **V3**：根据独立评审修复 GUAC-02 仅检查首个非空数据库密码的漏报（改为遍历检查全部 mysql/postgresql/sqlserver 密码）与 GUAC-09 非法值绕过（改为 != 'true'），自测 vuln_score=0 (8 findings), safe_score=100。

## 权威参照

- [Apache Guacamole Manual — Configuring Guacamole](https://guacamole.apache.org/doc/gug/configuring-guacamole.html)
- [Apache Guacamole Manual — Database & LDAP Authentication](https://guacamole.apache.org/doc/gug/jdbc-auth.html)
- [OWASP Configuration & Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
