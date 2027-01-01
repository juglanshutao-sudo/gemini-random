# Gotenberg v8 PDF 微服务 SSRF 与鉴权配置安全审计器

- **项目编号**：`gotenberg-env-pdf-sec-auditor--gem84g9--p06`
- **所属批次**：`20270101-gem-84g9`（槽位 `P06`，类别 `C`）
- **探索研发**：否 | **真实需求证据**：是 | **独立评审数**：1
- **入口文件**：`gotenberg_sec_auditor.py`

## 简介

面向 Gotenberg v8 HTML-to-PDF 微服务的 CLI 标志与 `.env` 静态安全审计工具，覆盖 Chromium `file://` 本地文件读取（LFI）、SSRF 允许列表缺失/宽泛正则、Basic Auth 用户名/弱口令、Webhook 回调 SSRF、复合 Go 时长 DoS 超时及不受信任 HTML JavaScript 执行风险。

## 运行与验证

运行 `python3 gotenberg_sec_auditor.py --self-test` 或 `python3 gotenberg_sec_auditor.py path/to/config [--json]`。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并运行首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审审查并形成结构化缺陷清单。
- **V3**：独立评审 Reviewer-B 检出 6 项缺陷（引号行内注释、无 `$` 宽泛正则、空 Basic Auth 用户名、空 `WEBHOOK_ALLOW_LIST=`、复合 Go 时长如 `1m30s`、文本模式未打印修复建议且缺退出码）→ V3 全部修复并通过全量自测（insecure=8 findings, hardened=0）。

## 参考资料

- [Gotenberg v8 Official Documentation — Chromium Module](https://gotenberg.dev/docs/routes#html-file-into-pdf-route)
- [Gotenberg v8 Official Documentation — Configuration & Security](https://gotenberg.dev/docs/configuration)
- [OWASP Server-Side Request Forgery (SSRF) Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
