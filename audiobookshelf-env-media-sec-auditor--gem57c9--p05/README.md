# Audiobookshelf 自托管有声书服务 .env 安全审计器

- **项目编号**：`audiobookshelf-env-media-sec-auditor--gem57c9--p05`（批次 `20261231-gem-57c9` · 槽位 `P05`）
- **分类**：C · 自托管配置与协议安全离线审计工具
- **阶段与状态**：`V3` · 已完成
- **独立评审**：1 名独立只读子智能体评审完成
- **真实需求证据**：Audiobookshelf 官方文档与 GitHub 安全/部署讨论长期反馈自托管用户因弱 TOKEN_SECRET、通配 CORS_ORIGIN、明文 OIDC/PUBLIC_URL、PUID=0 及误开 DISABLE_AUTH 导致会话劫持与跨站暴露风险。

## 简介

零依赖 Python CLI，离线审计 Audiobookshelf 自托管环境配置（10 条规则 `ABS-001`~`ABS-010`），覆盖弱/缺失 TOKEN_SECRET、DISABLE_AUTH、ALLOW_IFRAME、逗号分隔通配 CORS_ORIGIN、root UID/GID、非本地 HTTP/畸形 URL、缺失或弱 OIDC_CLIENT_SECRET、调试日志与公网直绑。

## 核心说明与复现

- 运行自测：`python3 audit_audiobookshelf.py --self-test`
- 审计配置文件：`python3 audit_audiobookshelf.py /path/to/.env --json`

## 迭代记录（V0 → V3）

- **V0**：完成历史 896 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：完成 1 名独立只读评审员审阅。
- **V3**：采纳独立评审员 B 建议：修复带尾随注释的引号值 `.env` 解析、修正空 `TOKEN_SECRET` 与 `JWT_SECRET_KEY` 回退键名归属、支持逗号列表型 `CORS_ORIGIN` 通配检测、补齐 `parsed.hostname` 畸形 URL 校验与空 `OIDC_CLIENT_SECRET` 告警，复跑自测全通过（`insecure_findings=10, hardened_score=100`）。

## 参考资料

- [Audiobookshelf Documentation — Environment Variables & Server Config](https://www.audiobookshelf.org/docs#server-environment-variables)
- [Audiobookshelf GitHub — Reverse Proxy & OIDC Security Guidance](https://github.com/advplyr/audiobookshelf)
- [OWASP Docker Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html)
