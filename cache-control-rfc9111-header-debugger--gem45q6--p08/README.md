# Cache-Control（RFC 9111）HTTP 缓存与私有泄露安全调试器

- **项目编号**：`cache-control-rfc9111-header-debugger--gem45q6--p08`（Batch `20261231-gem-45q6` / `P08`）
- **分类**：C — 安全审计与协议诊断工程工具（含真实需求证据）
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

纯前端 RFC 9111 Cache-Control 响应头解析与安全诊断工作台，检测认证/Set-Cookie 响应误设 public/s-maxage、缺少 no-store、互斥指令冲突、非法 delta-seconds、重复指令覆盖与超长 max-age。

## 真实需求证据

Web 应用与 CDN 网关配置 Cache-Control 不当时（如带 Set-Cookie/Authorization 的接口误加 public 或 s-maxage）是引发跨用户 Web 缓存欺骗与敏感数据泄露的典型高危缺陷（参见 RFC 9111 与 OWASP 缓存安全指南）。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 704 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #2 发现强化 splitDirectives 反斜杠转义引号解析、改用多值 Map 杜绝重复 max-age 覆盖掩盖 CC-007、新增 private+s-maxage 冲突检测及 RFC 9110 指令名合法性校验，且保留全量 escapeHtml() 防 DOM XSS（Node vm 全通过）。

## 权威参考（≥3）

- [RFC 9111: HTTP Caching (Cache-Control Specification)](https://datatracker.ietf.org/doc/html/rfc9111)
- [MDN Web Docs: Cache-Control HTTP Header](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Cache-Control)
- [OWASP Web Cache Deception & Caching Security Guidance](https://owasp.org/www-community/attacks/Cache_Poisoning)
