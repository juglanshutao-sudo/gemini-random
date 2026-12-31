# FreshRSS 自托管聚合器 config.php 安全审计器

- **项目 ID**：`freshrss-config-feed-sec-auditor--gem55a7--p06`
- **批次号**：`20261231-gem-55a7`（槽位 `P06`）
- **分类**：C · 自托管配置与协议安全离线审计工具
- **入口文件**：`audit_freshrss.py`
- **状态**：已完成（V3，独立评审 1 份）

## 项目摘要

离线解析 FreshRSS config.php（PHP 数组）与 JSON 配置的 Python 安全审计工具，覆盖 7 类高危配置（无认证、匿名读取、匿名刷新、短盐值、明文 HTTP base_url、不安全自动登录、非生产环境），自测不安全样本 7 项命中、加固样本 0 误报。

## 真实需求证据

FreshRSS 官方部署与反向代理安全文档明确警告 auth_type=none、allow_anonymous_refresh（可被未认证访问触发出站抓取/DoS）、弱 salt、unsafe_autologin_enabled 及 development 调试模式等常见误配。

## V0–V3 迭代记录

- **V0**：完成历史 864 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 1 名独立只读评审员代码与结果审查。
- **V3**：采纳独立评审员 B 意见：解析前剥离 PHP 块/行注释（/*...*/, //, #）、支持含逗号的引号字符串值、校验 JSON 根节点为 dict、修正第 72 行陈旧注释并新增注释防误报回归用例，自测通过 (insecure=7, hardened=0)。

## 权威参照（≥ 3 项）

- [FreshRSS Documentation — Configuration & Security Hardening](https://freshrss.github.io/FreshRSS/en/admins/02_Installation.html)
- [FreshRSS GitHub — Default config.default.php Reference](https://github.com/FreshRSS/FreshRSS/blob/edge/config.default.php)
- [OWASP SSRF Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
