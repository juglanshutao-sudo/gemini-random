# Calibre-Web 自托管电子书服务 .env 安全审计器

- **项目编号**：`calibre-web-env-ebook-sec-auditor--gem57c9--p06`（批次 `20261231-gem-57c9` · 槽位 `P06`）
- **分类**：C · 自托管配置与协议安全离线审计工具
- **阶段与状态**：`V3` · 已完成
- **独立评审**：1 名独立只读子智能体评审完成
- **真实需求证据**：Calibre-Web 与 LinuxServer.io 官方文档反复提醒生产环境禁开 OAUTHLIB_INSECURE_TRANSPORT、FLASK_DEBUG/Werkzeug 调试器及未锁定 tag 的 DOCKER_MODS 供应链风险。

## 简介

零依赖 Python CLI，离线审计 Calibre-Web 部署 `.env`（10 条规则 `CW-001`~`CW-010`），检测 OAUTHLIB_INSECURE_TRANSPORT、Flask/Werkzeug 调试与无 PIN 控制台、root 运行、缺失/弱 SECRET_KEY、关闭 SESSION_PROTECTION、无保护反向代理登录头、管道分隔未锁定 DOCKER_MODS、HTTP/畸形 URL 与 DEBUG 日志。

## 核心说明与复现

- 运行自测：`python3 audit_calibre_web.py --self-test`
- 审计配置文件：`python3 audit_calibre_web.py /path/to/.env --json`

## 迭代记录（V0 → V3）

- **V0**：完成历史 896 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：完成 1 名独立只读评审员审阅。
- **V3**：采纳独立评审员 B 建议：修复带尾随注释的引号 `.env` 解析、将缺失/空 `SECRET_KEY` 纳入 `CW-005` 告警、按 `|` 逐项检查多模块 `DOCKER_MODS` 固定版本、补齐 `p.hostname` 畸形 URL 校验，复跑自测全通过（`bad_rules=10, good_score=100`）。

## 参考资料

- [Calibre-Web GitHub — Installation, OAuth & Reverse Proxy Docs](https://github.com/janeczku/calibre-web)
- [LinuxServer.io — docker-calibre-web Environment & DOCKER_MODS](https://docs.linuxserver.io/images/docker-calibre-web/)
- [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
