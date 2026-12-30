# Alt-Svc（RFC 7838 / HTTP/3 QUIC）响应头安全解析与调试器

- **项目编号**：`alt-svc-http3-quic-header-debugger--gem44p5--p08`（Batch `20261231-gem-44p5` / `P08`）
- **分类**：C — 安全审计与协议诊断工程工具（含真实需求证据）
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

纯前端 RFC 7838 / RFC 9114 Alt-Svc 响应头解析与安全诊断工作台，支持多行头合并、QUIC 版本校验、ma 过期异常、明文降级端口 80 风险、跨源劫持提示与安全建议生成。

## 真实需求证据

CDN 与边缘网关在灰度切换 HTTP/3（QUIC）时经常因 Alt-Svc 语法错误、过大 ma 缓存时间、指向失效端口或跨主机重定向导致浏览器长时间连接降级与安全告警（参见 RFC 7838 与 MDN 排障指南）。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 688 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #2 发现彻底修复 DOM XSS（引入 escapeHtml()）、实现严格 [ipv6]:port 与 1..65535 端口校验（避免 :8080 误报 ALT-003）、支持重复 Alt-Svc 头合并、大小写不敏感 clear 及引号感知分词（Node vm 复验全通过）。

## 权威参考（≥3）

- [RFC 7838: HTTP Alternative Services](https://datatracker.ietf.org/doc/html/rfc7838)
- [RFC 9114: HTTP/3 (QUIC Alternative Service Discovery)](https://datatracker.ietf.org/doc/html/rfc9114)
- [MDN Web Docs: Alt-Svc HTTP Header](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Alt-Svc)
