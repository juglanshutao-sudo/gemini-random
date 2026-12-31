# Tandoor Recipes 自托管食谱平台 .env 安全审计器

- **项目编号**：`tandoor-recipes-env-sec-auditor--gem57c9--p07`（批次 `20261231-gem-57c9` · 槽位 `P07`）
- **分类**：C · 自托管配置与协议安全离线审计工具
- **阶段与状态**：`V3` · 已完成
- **独立评审**：1 名独立只读子智能体评审完成
- **真实需求证据**：Tandoor Recipes 官方生产部署手册与 Django 安全检查清单明确要求关闭 DEBUG、收紧 ALLOWED_HOSTS/CSRF_TRUSTED_ORIGINS、强化数据库口令与 SSL 并谨慎配置开放注册与社交登录默认权限。

## 简介

零依赖 Python CLI，离线审计 Tandoor Recipes（Django）`.env` 配置（10 条规则 `TDR-001`~`TDR-010`），覆盖缺失/弱 SECRET_KEY、DEBUG=1、通配 ALLOWED_HOSTS、弱 PostgreSQL 密码与远程库无 TLS、HTTP/畸形 CSRF_TRUSTED_ORIGINS、GUNICORN_MEDIA、开放注册、SOCIAL_DEFAULT_ACCESS 与 REMOTE_USER_AUTH 风险。

## 核心说明与复现

- 运行自测：`python3 audit_tandoor.py --self-test`
- 审计配置文件：`python3 audit_tandoor.py /path/to/.env --json`

## 迭代记录（V0 → V3）

- **V0**：完成历史 896 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：完成 1 名独立只读评审员审阅。
- **V3**：采纳独立评审员 B 建议：修复带尾随注释的引号 `.env` 解析并补齐 `CSRF_TRUSTED_ORIGINS` 的 `p.hostname` 畸形 URL 校验，复跑自测全通过（`bad_rules=10, good_score=100`）。

## 参考资料

- [Tandoor Recipes Docs — System Configuration & Environment Variables](https://docs.tandoor.dev/system/configuration/)
- [Django Documentation — Deployment Security Checklist](https://docs.djangoproject.com/en/stable/howto/deployment/checklist/)
- [OWASP Cross-Site Request Forgery Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)
