# Redash 自托管 BI 平台 (.env) 离线安全配置审计器

- **批次 / 槽位**：`20261231-gem-72u6` / `P07`
- **分类**：C · 自托管配置与协议离线安全审计工具
- **状态**：已完成（`V3`）
- **独立评审数**：1 名
- **入口文件**：`audit_redash.py`

## 项目简介

面向自托管 Redash BI 实例的离线 .env 安全扫描器，检测弱/复用 REDASH_COOKIE_SECRET 与 REDASH_SECRET_KEY、数据库弱口令（豁免 Unix Socket）、远程 PG sslmode、远程 Redis 认证/TLS、HTTPS 强制、存储型 XSS 开关与多源 CORS 通配符。

## 真实需求证据

Redash 历史安全公告（含官方默认 Cookie Secret 复用与 REDASH_ALLOW_SCRIPTS_IN_USER_INPUT 存储型 XSS）使其 .env 配置基线成为自托管 BI 安全巡检的高频刚需。

## 实测验证结果

python3 audit_redash.py --self-test 通过：vuln_findings=11, hardened_score=100, unix_sock_score=100。

## 独立评审与 V3 修复记录

- **V2 独立评审**：独立评审员 B 评 PASS_WITH_FIXES：指出 is_local 包含空串、Unix Socket 连接串被误报 RD-003、query 参数 sslmode 大小写敏感、逗号分隔 CORS 列表中的 '*' 会漏检，以及 .env 缺少 BOM/反斜杠转义。
- **V3 修复与复验**：移除 is_local 空串、为 Unix Socket 连接串豁免 RD-003、将 sslmode 查询键改为大小写不敏感、对 CORS 列表按逗号拆解检测 '*' 并完善 BOM/反转义解析，自测全通过。

## 参考资料

- [Redash Docs — Environment Variables Settings](https://redash.io/help/open-source/admin-guide/env-vars-settings)
- [Redash Security Advisory — Default Secret Key & Session Signing](https://github.com/getredash/redash/security/advisories)
- [OWASP Cross Site Scripting Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)
