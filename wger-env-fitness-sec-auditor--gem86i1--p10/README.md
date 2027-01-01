# wger (自托管健身与营养管理) `.env` 安全配置审计器

- **项目编号**：`wger-env-fitness-sec-auditor--gem86i1--p10`（批次 `20270101-gem-86i1` / 槽位 `P10`）
- **分类**：C · 真实运维需求与离线安全审计工具
- **状态**：已完成（V3）｜独立评审数：1
- **入口文件**：`wger_env_auditor.py`

## 简介
面向开源自托管健身营养平台 wger 的离线 `.env` 安全审计 CLI，检测 SECRET_KEY 与 JWT SIGNING_KEY 复用/弱值、DJANGO_DEBUG、弱数据库口令、非回环明文 CSRF_TRUSTED_ORIGINS/SITE_URL、开放注册与 SSL 重定向关闭。

## V0–V3 迭代摘要
- **V0**：与历史 1,360 项零重叠查重并完成 `lab/coordination` 登记。
- **V1**：核心代码落地与自动化自测/基准验证通过。
- **V2**：完成 1 名独立只读评审。
- **V3**：根据独立评审修复：按逗号/空白拆分 CSRF_TRUSTED_ORIGINS 并通过 urlparse 逐项判定非回环明文 http://（防止 localhost 绕过检测）、支持行内 # 注释剥离与 export、重命名变量 guest_users。

## 权威参照（≥ 3 项）
- [wger Official Documentation — Production Deployment & Settings](https://wger.readthedocs.io/en/latest/production/production.html)
- [wger GitHub Repository — docker/prod.env Reference](https://github.com/wger-project/wger)
- [OWASP Django Security Cheat Sheet](https://cheatsheetseries.owasp.org/)
