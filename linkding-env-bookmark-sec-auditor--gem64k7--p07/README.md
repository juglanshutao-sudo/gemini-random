# Linkding 自托管书签管理器 .env 零依赖安全审计器

- **项目编号**：`linkding-env-bookmark-sec-auditor--gem64k7--p07`
- **所属批次**：`20261231-gem-64k7`（槽位 `P07`）
- **分类**：C · 真实需求安全审计、协议调试与工程工具
- **状态**：已完成（V3）
- **入口文件**：`audit_linkding.py`

## 项目概述

零外部依赖的 Linkding .env 配置安全审计器，支持 export 前缀、引号转义与行内注释解析，覆盖 LKD-001 至 LKD-008 共 8 条安全规则（超级用户口令、CSRF 来源、远程 Postgres TLS、反代认证头、SSRF 开关与会话寿命）。

## 真实需求证据

自托管书签服务 Linkding 广泛以 Docker .env 方式部署，用户常在 .env 中遗留弱 LD_SUPERUSER_PASSWORD、通配或 HTTP LD_CSRF_TRUSTED_ORIGINS、无 TLS 远程 PostgreSQL、未指定头部即开启反向代理认证或开启 LD_DISABLE_URL_VALIDATION 引发 SSRF 风险。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 1,008 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 FAIL：指出 V1 阶段 audit_linkding.py 为 0 字节空文件，尚未落地实现。
- **V3**：已从零完整实现 audit_linkding.py（零外部依赖，支持 export 前缀/引号/行内注释解析、8 条安全规则 LKD-001 至 LKD-008、--json 报告、--self-test 与文件异常优雅退出），实测 8/8 规则全通过（insecure=0/F, hardened=100/A）。

## 参考资料

- [sissbruecker/linkding — Official Options & Environment Variables Documentation](https://linkding.link/options/)
- [Django Documentation — Cross Site Request Forgery (CSRF_TRUSTED_ORIGINS)](https://docs.djangoproject.com/en/stable/ref/settings/#csrf-trusted-origins)
- [OWASP — Server-Side Request Forgery (SSRF) Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
