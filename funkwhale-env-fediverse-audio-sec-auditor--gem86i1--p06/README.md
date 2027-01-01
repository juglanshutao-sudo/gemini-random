# Funkwhale (Fediverse 联邦音频) `.env` 安全配置审计器

- **项目编号**：`funkwhale-env-fediverse-audio-sec-auditor--gem86i1--p06`（批次 `20270101-gem-86i1` / 槽位 `P06`）
- **分类**：C · 真实运维需求与离线安全审计工具
- **状态**：已完成（V3）｜独立评审数：1
- **入口文件**：`funkwhale_env_auditor.py`

## 简介
面向 ActivityPub 联邦音频平台 Funkwhale 的离线 `.env` 安全审计工具，核查 DJANGO_SECRET_KEY 强度、DEBUG 开关、HTTPS 联邦协议、API 绑定地址、PostgreSQL 密码与 TLS、Redis 认证及 ALLOWED_HOSTS 通配符风险。

## V0–V3 迭代摘要
- **V0**：与历史 1,360 项零重叠查重并完成 `lab/coordination` 登记。
- **V1**：核心代码落地与自动化自测/基准验证通过。
- **V2**：完成 1 名独立只读评审。
- **V3**：根据独立评审修复：剥离未加引号的行内 # 注释、为 urlparse 增加异常保护、结构化解析 DATABASE_URL 弱口令与远程非 TLS（FW-012），并检查远程 Redis 弱密码。

## 权威参照（≥ 3 项）
- [Funkwhale Official Documentation — Environment Configuration](https://docs.funkwhale.audio/administrator/configuration/env-file.html)
- [Django Deployment Security Checklist](https://docs.djangoproject.com/en/stable/howto/deployment/checklist/)
- [W3C ActivityPub Recommendation](https://www.w3.org/TR/activitypub/)
