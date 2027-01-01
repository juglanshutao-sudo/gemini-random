# RFC 9457 HTTP Problem Details 规范合规与敏感泄露安全调试器

- **项目编号**：`rfc9457-problem-details-sec-debugger--gem91n6--p08`（批次 `20270101-gem-91n6` · 槽位 `P08`）
- **分类**：`C` — 零依赖安全审计与运维工具（真实需求证据）
- **迭代状态**：`V3` 已完成（独立评审数：`1`）

## 简介与核心结果

交互式浏览器端 RFC 9457 (取代 RFC 7807) HTTP API 错误载荷校验与安全审计工具，校验 type/title/status/instance 结构合规并深度递归扫描堆栈路径、SQL 报错、Bearer/API Key 凭据及 XSS 注入风险。

## 快速运行

- 入口文件：`index.html`
- 运行方式：在浏览器打开 `index.html`

## V0–V3 迭代与独立评审修复

- **V0**：完成历史批次去重登记与权威参照调研。
- **V1**：完成核心功能实现、单元测试/验证器/12 种子基准实验。
- **V2**：由 1 名独立只读子智能体执行代码与实验审查。
- **V3**：根据独立评审（NEEDS_FIX）修复 RFC9457-SEC-04 正则中误写入的 \x08 退格符为合法词边界 \b 以准确检出 <script>，并新增完整 escHtml() 转义 severity/id/field/message 消除输出面板 DOM XSS 风险。

## 权威参照（References）

- [IETF RFC 9457 — Problem Details for HTTP APIs](https://www.rfc-editor.org/rfc/rfc9457)
- [OWASP API Security Top 10 — Improper Inventory & Error Handling](https://owasp.org/API-Security/)
- [MDN Web Docs — HTTP Response Status Codes & Error Responses](https://developer.mozilla.org/en-US/docs/Web/HTTP/Status)
