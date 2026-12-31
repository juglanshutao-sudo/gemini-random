# RFC 8288 HTTP Link 响应头解析与安全调试器

- **项目 ID**：`link-header-rfc8288-web-linking-debugger--gem52x4--p08`
- **所属批次**：`20261231-gem-52x4`（槽位 `P08`）
- **类别**：C · 真实需求安全审计与协议调试工具
- **入口文件**：`index.html`
- **独立评审份数**：1（状态：已完成 V3）
## 项目概述

交互式 RFC 8288 Web Linking（Link 响应头）词法解析与安全诊断工具，支持引号逗号转义、RFC 8187 title*（UTF-8 与 ISO-8859-1）解码、rel=preload 的 as/crossorigin 校验、CRLF 注入、危险 URI Scheme 与 URL 级内网 SSRF 检测。

## V0—V3 迭代与评审修复记录

- **V0**：完成历史 816 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码、单元测试/对照实验与首轮运行验证。
- **V2**：组织 1 名独立只读评审员完成代码、边界条件与统计严谨性审计。
- **V3**：采纳独立评审意见：将内网 SSRF 检测升级为 new URL(uri) 主机名解析（阻断 user@127.0.0.1 绕过、覆盖 172.16/12 与 IPv6 ULA/Link-Local，消除 localhost.attacker.com 误报），修复 RFC 8187 ISO-8859-1 字节解码与空 ext-value，并过滤 ;; 空参数与控制字符绕过。

## 权威参照

- [IETF RFC 8288 — Web Linking](https://datatracker.ietf.org/doc/html/rfc8288)
- [IETF RFC 8187 — Indicating Character Encoding and Language for HTTP Header Field Parameters](https://datatracker.ietf.org/doc/html/rfc8187)
- [MDN Web Docs — HTTP Link Header](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Link)
