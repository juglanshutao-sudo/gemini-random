# Supabase 自托管 Docker (.env) 离线安全配置审计器

- **批次 / 槽位**：`20261231-gem-72u6` / `P05`
- **分类**：C · 自托管配置与协议离线安全审计工具
- **状态**：已完成（`V3`）
- **独立评审数**：1 名
- **入口文件**：`audit_supabase.py`

## 项目简介

面向自托管 Supabase Docker 部署的离线 .env 安全审计工具，覆盖默认 JWT_SECRET/低熵密钥、公开演示 ANON/SERVICE_ROLE JWT 与三段式格式校验、PostgreSQL/Studio 弱口令、非 HTTPS 外部 URL（含空主机名与 ws://）、远程 PG SSL 及匿名/自动确认认证风险。

## 真实需求证据

Supabase 官方自托管安全加固文档与社区高频事故显示，大量自托管实例因直接沿用 .env.example 中的默认 JWT_SECRET、演示 SERVICE_ROLE_KEY 与弱数据库密码导致全库接管。

## 实测验证结果

python3 audit_supabase.py --self-test 通过：vuln_findings=13 (score=0), hardened_score=100。

## 独立评审与 V3 修复记录

- **V2 独立评审**：独立评审员 B 评 PASS_WITH_FIXES：指出 is_local_host 包含空串导致畸形 URL 绕过 SB-006、缺少 BOM/反斜杠转义处理、未拦截 ws:///ftp:// 等非 HTTPS 协议、SB-004 未校验三段式 JWT 结构且 JWT_SECRET 缺少低熵检测。
- **V3 修复与复验**：移除 is_local_host 空串、增加 BOM 与双引号反斜杠反转义、将 SB-006 升级为严格非 HTTPS 拒绝与空主机名拦截、补充三段式 JWT 格式校验及字符熵检查，自测通过（高危 13 项 / 加固 100 分）。

## 参考资料

- [Supabase Docs — Self-Hosting with Docker (Securing Your Services)](https://supabase.com/docs/guides/self-hosting/docker)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
- [PostgreSQL Documentation — SSL Support (sslmode)](https://www.postgresql.org/docs/current/libpq-ssl.html)
