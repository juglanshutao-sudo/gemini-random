# Karakeep (Hoarder) 自托管书签归档服务 .env 安全审计器

- **项目编号**：`karakeep-hoarder-env-sec-auditor--gem57c9--p10`（批次 `20261231-gem-57c9` · 槽位 `P10`）
- **分类**：C · 自托管配置与协议安全离线审计工具
- **阶段与状态**：`V3` · 已完成
- **独立评审**：1 名独立只读子智能体评审完成
- **真实需求证据**：Karakeep (原 Hoarder) 官方安装与 OAuth 文档明确警示弱 NEXTAUTH_SECRET/MEILI_MASTER_KEY、开启 OAUTH_ALLOW_DANGEROUS_EMAIL_ACCOUNT_LINKING、CRAWLER_IGNORE_SSL_ERRORS 与未关闭公开注册带来的接管和 SSRF/磁盘耗尽风险。

## 简介

零依赖 Python CLI，离线审计 Karakeep (Hoarder) 部署 `.env`（9 条规则 `KK-001`~`KK-009`），覆盖 NEXTAUTH_SECRET、MEILI_MASTER_KEY、NEXTAUTH_URL、开放注册、危险 OAuth 邮箱自动关联、明文远程 Meilisearch/Ollama/OAuth 端点、非法或过大 MAX_ASSET_SIZE_MB、爬虫忽略 SSL 校验及调试日志。

## 核心说明与复现

- 运行自测：`python3 audit_karakeep.py --self-test`
- 审计配置文件：`python3 audit_karakeep.py /path/to/.env --json`

## 迭代记录（V0 → V3）

- **V0**：完成历史 896 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：完成 1 名独立只读评审员审阅。
- **V3**：采纳独立评审员 B 建议：修复带尾随注释的引号 `.env` 解析、补齐全部 URL 规则的 `p.hostname` 畸形校验，并为 `MAX_ASSET_SIZE_MB` 增加 `math.isfinite` 与非正数（`<=0`）边界告警，复跑自测全通过（`bad_rules=9, good_score=100`）。

## 参考资料

- [Karakeep (Hoarder) Documentation — Configuration & Environment Variables](https://docs.karakeep.app/configuration)
- [NextAuth.js / Auth.js — Dangerous Email Account Linking Security Note](https://authjs.dev/concepts/faq)
- [Meilisearch Documentation — Security & Master Key Best Practices](https://www.meilisearch.com/docs/learn/security/master_api_keys)
