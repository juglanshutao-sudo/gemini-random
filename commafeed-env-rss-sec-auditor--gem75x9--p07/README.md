# CommaFeed 自托管 RSS 阅读器 (.env / application.properties) 离线安全审计器

- **项目编号**：`commafeed-env-rss-sec-auditor--gem75x9--p07`（Batch `20270101-gem-75x9` / `P07`）
- **类别**：C · 自托管配置与协议离线安全审计工具
- **入口文件**：`audit_commafeed.py`
- **独立评审**：1 名独立评审员已完成审阅并复验通过（V3）

## 项目简介

针对 CommaFeed 自托管 RSS 聚合器的离线配置安全审计 CLI，检测默认管理员口令、开放公开注册、关闭 SSRF 私有网段防护、未限制抓取超时/重定向、明文 HTTP 基础 URL 及弱数据库凭据等 10 项核心风险。

## 真实需求证据

CommaFeed 作为服务端主动抓取外部 RSS/Atom 源的自托管应用，若开放匿名注册或未阻断内网 IP 抓取与默认口令，极易被利用为内网 SSRF 跳板。

## V0–V3 迭代记录

- **V0**：完成历史 1,184 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 PASS：自测（vulnerable=10, hardened=0）全部命中且零误报，规则覆盖 SSRF 与认证加固核心面；仅需将项目目录归位至仓库根目录。
- **V3**：完成目录规范归位至仓库根目录，复验自测结果 vulnerable=10、hardened=0 稳定通过。

## 权威参考资料

- [CommaFeed GitHub Repository & Configuration Guide](https://github.com/Athou/commafeed)
- [OWASP Server-Side Request Forgery (SSRF) Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
- [Quarkus Configuration Reference](https://quarkus.io/guides/config-reference)
