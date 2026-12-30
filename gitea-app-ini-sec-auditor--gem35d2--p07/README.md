# Gitea (app.ini) 代码托管服务器安全配置审计器

- **项目编号**：`gitea-app-ini-sec-auditor--gem35d2--p07`
- **批次与槽位**：`20261231-gem-35d2` / `P07`（类别 C：真实需求安全配置审计与协议调试工具）
- **入口文件**：`gitea_auditor.py`
- **独立评审份数**：1
## 摘要

面向自建 Gitea app.ini 的分节安全审计器，覆盖 INSTALL_LOCK、弱密钥（SECRET_KEY/INTERNAL_TOKEN/JWT_SECRET）、明文 HTTP、pprof 暴露、开放注册、Cookie Secure 与 Webhook SSRF 防护。

## 真实需求证据

自建 Git 平台的 Webhook SSRF（ALLOWED_HOST_LIST 放行内网/loopback）与未开启 COOKIE_SECURE / pprof 暴露是 DevSecOps 审计的典型高危风险。

## 迭代记录（V0—V3）

- **V0**：零重叠立项与协调分支登记。
- **V1**：核心代码实现、自动化验证与基准实验。
- **V2**：独立评审员 #2 检出 2 个 MAJOR（未先处理引号导致含 # 密钥截断；WEBHOOK 子串匹配对 private-partner 误报且漏报 loopback）。
- **V3**：重构引号感知 strip_ini_value、改为逗号分词精确匹配 SSRF 危险项（含 loopback/127.*/169.254.*）、新增 INTERNAL_TOKEN/JWT_SECRET 检查并通过 V3 --self-test 2/2。

## 权威参照

- [Gitea Docs — Configuration Cheat Sheet (app.ini)](https://docs.gitea.com/administration/config-cheat-sheet)
- [OWASP — Server-Side Request Forgery Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
- [CWE-918 — Server-Side Request Forgery (SSRF)](https://cwe.mitre.org/data/definitions/918.html)
