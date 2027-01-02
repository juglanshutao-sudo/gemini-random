# RFC 9309 robots.txt 爬虫策略与敏感路径泄露离线审计器 CLI

- **项目编号**：`rfc9309-robots-txt-sec-auditor--gem112j9--p07`
- **所属批次**：`20270102-gem-112j9`（槽位 `P07`）
- **分类**：`C` — 离线安全审计与配置调试工具
- **入口文件**：`audit_robots.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：`1`

## 项目简介

零依赖纯 Python RFC 9309 robots.txt 合规与安全审计器，支持最长产品标识前缀匹配（User-agent）、最长路径 Allow/Disallow 优先级判定，并检测 500 KiB 截断风险、孤立指令、敏感后台路径暴露（信息侦察面）、意外全站屏蔽、明文 HTTP Sitemap 及非标指令。

## 真实需求证据

RFC 9309（2022）将 robots.txt 正式标准化，运维与 SEO 团队在上线发布中常误将 /admin/、/backups/、/.env 等敏感路径写入 Disallow 暴露攻击面，或误留 User-agent: * / Disallow: / 导致整站掉出搜索引擎索引。

## 迭代记录（V0–V3）

- **V0**：完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**：1 名独立评审（B）给出 PASS_WITH_FIXES：指出 is_allowed() 仅做精确 UA 匹配未实现 RFC 9309 §2.2.1 产品前缀匹配、SENSITIVE_PATTERNS 缺少路径边界导致 /configuration-guide 误报、单文件 Allow: /favicon.ico 意外抑制 ROB-004。
- **V3**：实现 RFC 9309 最长产品标识前缀匹配（Googlebot 匹配 Googlebot-Image）、为敏感路径正则增加 (?:/|$|\?|#) 边界、收紧 ROB-004 抑制条件仅认根目录/目录级 Allow，回归自测全通过（bad=30, clean=100）。

## 权威参照（≥3）

- [IETF RFC 9309 — Robots Exclusion Protocol](https://datatracker.ietf.org/doc/html/rfc9309)
- [Google Search Central — How Google Interprets robots.txt](https://developers.google.com/search/docs/crawling-indexing/robots/robots_txt)
- [OWASP WSTG — Review Webserver Metafiles for Information Leakage (WSTG-INFO-03)](https://owasp.org/www-project-web-security-testing-guide/latest/4-Web_Application_Security_Testing/01-Information_Gathering/03-Review_Webserver_Metafiles_for_Information_Leakage)
