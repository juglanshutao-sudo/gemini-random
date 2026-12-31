# Memos 知识库 .env 与 Go MySQL DSN 安全审计器

- **项目编号**：`memos-env-notes-sec-auditor--gem62h5--p06`（批次 `20261231-gem-62h5` · 槽位 `P06`）
- **分类**：C · 真实需求安全配置审计与协议调试器
- **入口文件**：`audit_memos.py`
- **探索研发**：否 ｜ **真实需求证据**：是 ｜ **独立评审数**：1

## 项目摘要

面向开源轻量知识库 Memos 的生产部署安全审计工具，覆盖 MEMOS_MODE、网络绑定暴露、HTTPS 实例 URL、PostgreSQL/MySQL（含 Go go-sql-driver/mysql @tcp() 格式）DSN 凭据与强制 TLS、公开访问开关与持久化目录检查。内置自测实测 secure=0、vulnerable=9、malformed_url=handled。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 976 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 NEEDS_FIX：指出 Go 风格 MySQL DSN（user:pass@tcp(host:port)/db?params）未被解析、远程 MySQL 允许 tls=preferred 降级风险、/tmp 前缀误报 /tmp_persistent、无主机名 URL（https://）漏报以及 safe_urlparse 未捕获非法端口。
- **V3**：V3 全面修复全部 5 项缺陷：新增 parse_go_mysql_dsn 解析器、远程 MySQL 仅放行 tls∈{true,custom}、精确匹配 /tmp 与 /tmp/、拦截空 hostname URL 并在 safe_urlparse 中校验 parsed.port；回归测试与 --self-test 全通过。

## 权威参照

- [Memos Official Documentation — Configuration & Environment Variables](https://www.usememos.com/docs/install/runtime-options)
- [Go-SQL-Driver/MySQL — DSN (Data Source Name) Specification](https://github.com/go-sql-driver/mysql#dsn-data-source-name)
- [PostgreSQL Documentation — SSL Support (sslmode)](https://www.postgresql.org/docs/current/libpq-ssl.html)
