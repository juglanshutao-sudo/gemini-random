# Documenso 自托管电子签章平台 .env 安全审计器

- **项目 ID**：`documenso-env-esign-sec-auditor--gem52x4--p06`
- **所属批次**：`20261231-gem-52x4`（槽位 `P06`）
- **类别**：C · 真实需求安全审计与协议调试工具
- **入口文件**：`audit_documenso.py`
- **独立评审份数**：1（状态：已完成 V3）
## 项目概述

针对 Documenso 自托管电子签章环境的 9 项高危配置审计工具，校验 NEXTAUTH_SECRET、双层加密密钥独立性、P12 签章证书口令、PostgreSQL sslmode、HTTPS 域名、开放注册关闭与 S3 传输加密；--self-test 实测 insecure=9 / hardened=0。

## V0—V3 迭代与评审修复记录

- **V0**：完成历史 816 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码、单元测试/对照实验与首轮运行验证。
- **V2**：组织 1 名独立只读评审员完成代码、边界条件与统计严谨性审计。
- **V3**：采纳独立评审意见：修复 parse_env 的 export 与行内注释解析，对数据库 URL 密码先 unquote() 再评估强度并取最后一个 sslmode 参数，校验 postgres/postgresql scheme，且对原生 AWS S3 空自定义端点避免误报。

## 权威参照

- [Documenso Docs — Self-Hosting Environment Variables](https://docs.documenso.com/developers/self-hosting/docker)
- [OWASP Cryptographic Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html)
- [PostgreSQL Docs — SSL Support (sslmode)](https://www.postgresql.org/docs/current/libpq-ssl.html)
