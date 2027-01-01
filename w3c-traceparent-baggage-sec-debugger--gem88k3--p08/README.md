# W3C Trace Context 与 Baggage 离线协议校验及 PII/密钥防泄露调试器

- **项目编号**：`w3c-traceparent-baggage-sec-debugger--gem88k3--p08`
- **所属批次**：`20270101-gem-88k3` (`P08`)
- **类别**：C — 离线安全配置审计与协议调试工具
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目摘要

纯前端零外联的 W3C Trace Context Level 1/2 (`traceparent`/`tracestate`) 与 W3C Baggage 协议语法与安全审计器，严格校验 32 位非全零 trace-id、16 位非全零 parent-id、trace-flags 位掩码、UTF-8 字节上限（512B/8192B）、tracestate 值字符集与重复键，并拦截 Baggage 中明文或双重 URL 编码透传的 JWT、API Key 前缀与 Email PII。

## 真实需求证据

真实需求证据：微服务与 OpenTelemetry 分布式追踪实践中，开发者常将用户 Email、JWT 或内部 API Key 误写入 W3C Baggage，导致敏感凭证随 HTTP 头跨第三方网关与日志系统明文扩散；离线浏览器调试器可在零数据外传前提下快速定位违规头字段。

## 迭代记录（V0—V3）

- **V0**：完成历史 1,392 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成可运行核心实现、自动化自测脚本（及探索实验 12 种子对照基准与可视化图表）。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：修复独立安全评审发现的 CRITICAL DOM XSS 漏洞：引入 escHtml() 对 parsedBox 与 findingsBox 所有用户可控输出进行严格 HTML 转义；使用 TextEncoder 按 UTF-8 字节数校验 512B/8192B 上限；新增 tracestate 值字符集校验（W3C-TS-006）、baggage 重复键告警（W3C-BG-004）、双重 URL 解码（捕获 %2540）及 API Key 值前缀检测（W3C-BG-SEC-004）。

## 权威参考（≥3）

- [W3C Recommendation — Trace Context Level 1 / Level 2](https://www.w3.org/TR/trace-context/)
- [W3C Working Draft — Baggage Specification (Security & Privacy Considerations)](https://www.w3.org/TR/baggage/)
- [OpenTelemetry Specification — Context Propagation & Sensitive Data Guidelines](https://opentelemetry.io/docs/specs/otel/context/api-propagators/)
