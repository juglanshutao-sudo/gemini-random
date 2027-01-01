# WebSocket (RFC 6455) 握手校验与 CSWSH 安全调试器

- **批次 / 槽位**：`20270101-gem-83f8` / `P08`
- **分类**：Cat C | **探索项目**：否 | **真实需求证据**：是 | **独立评审**：1 名
- **入口文件**：`index.html`
- **当前状态**：已完成（V0 → V3 全周期闭环）

## 项目简介

纯前端离线 WebSocket (RFC 6455) 握手调试与跨站 WebSocket 劫持 (CSWSH) 审计工具，内置纯 JS SHA-1 计算 Sec-WebSocket-Accept（通过 RFC 6455 §4.2.2 官方测试向量 s3pPLMBiTxaQ9kYGzzhZRbK+xOo=），V3 完成 DOM XSS 转义、Connection 精确分词、URL.hostname 回环校验与重复请求头走私检测。

## 真实需求证据

跨站 WebSocket 劫持 (CSWSH / PortSwigger Web Security Academy) 与 RFC 6455 Sec-WebSocket-Accept 计算排错是现代 Web 安全审计与前后端联调中的高频刚需。

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心算法/交互界面/安全规则集并完成首轮自动化自测与基准实验。
- **V2**：组织 1 名独立评审员开展代码、实验与安全审查。
- **V3**：独立评审 Reviewer-B 检出 4 项关键安全缺陷：out.innerHTML 未转义导致 DOM XSS、Connection 用 includes 子串绕过、Origin 明文 HTTP 检查可被 http://localhost.evil.test 绕过、重复请求头走私漏报 → V3 已全部修复（escapeHtml 全量转义、Connection 逗号精确分词、URL.hostname 严格回环校验、重复头 MEDIUM 告警），Node VM 5 项安全用例全通过。

## 参考资料

- [IETF RFC 6455 — The WebSocket Protocol](https://datatracker.ietf.org/doc/html/rfc6455)
- [PortSwigger Web Security Academy — Cross-Site WebSocket Hijacking](https://portswigger.net/web-security/websockets/cross-site-websocket-hijacking)
- [OWASP WebSocket Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html)
