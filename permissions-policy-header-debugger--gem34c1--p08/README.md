# P08 — HTTP Permissions-Policy (W3C) 浏览器安全响应头解析与审计调试器

- **项目 ID**：`permissions-policy-header-debugger--gem34c1--p08`
- **所属批次**：`20261231-gem-34c1`
- **类别**：`C`（安全配置审计与协议合规工程工具）
- **入口文件**：`index.html`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

纯前端零依赖 W3C Permissions-Policy / RFC 8941 结构化安全响应头调试器，检测高危硬件传感器（camera/microphone/geolocation/payment/usb）通配符 *、明文 http:// 来源、未加引号来源、重复指令及遗留 Feature-Policy 语法，全程 textContent 防 XSS。

## 真实需求证据

Web 安全加固中，运维迁移 Feature-Policy 至 Permissions-Policy 时常因混用分号/单引号或误配 camera=* 导致浏览器静默忽略策略并开放第三方 iframe 传感器权限。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`index.html`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #1 确认 XSS 防护严密、核心规则准确，指出合法 https://localhost / https://127.0.0.1 来源会被域名正则误拒（MINOR）。
- **V3**：V3 扩展 origin 正则支持 https://localhost 与 https://127.0.0.1 并约束端口位数，复验 Node vm.Script 语法通过。

## 权威参照

- [W3C Permissions Policy Editor's Draft](https://w3c.github.io/webappsec-permissions-policy/)
- [IETF RFC 8941 — Structured Field Values for HTTP](https://datatracker.ietf.org/doc/html/rfc8941)
- [MDN Web Docs — Permissions-Policy HTTP Header](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Permissions-Policy)
