# P08 — SMTP TLS-RPT (RFC 8460) TXT 记录解析与安全合规调试器

- **项目 ID**：`tls-rpt-rfc8460-policy-debugger--gem33b2--p08`
- **所属批次**：`20261231-gem-33b2`
- **类别**：`C`（安全配置审计与协议合规工程工具）
- **入口文件**：`index.html`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

纯前端零依赖 RFC 8460 (_smtp._tls.<domain>) TXT 记录合规调试器，支持多段双引号 DNS 字符串拼接、v=TLSRPTv1 位置与版本强校验、rua= mailto:/https://（含 Punycode TLD）与明文 http:// 拦截，全程采用 textContent 防止 XSS。

## 真实需求证据

邮件安全运维在部署 MTA-STS 与 TLS-RPT 时，常因 TXT 记录引号切分错误、重复 rua 标签或误填 http:// 上报地址导致接收端静默丢弃加密故障报告。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`index.html`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #1 验证 XSS-safe textContent 渲染与 RFC 8460 核心校验无误，建议支持国际化 Punycode 顶级域（xn--）及多段引用 DNS TXT 字符串拼接（MINOR）。
- **V3**：V3 补充多段引号 TXT 拼接与 Punycode TLD 正则支持，复验 Node vm.Script 语法通过。

## 权威参照

- [IETF RFC 8460 — SMTP TLS Reporting (TLSRPT)](https://datatracker.ietf.org/doc/html/rfc8460)
- [IETF RFC 8461 — SMTP MTA Strict Transport Security (MTA-STS)](https://datatracker.ietf.org/doc/html/rfc8461)
- [Google Workspace Admin Help — Turn on TLS Reporting](https://support.google.com/a/answer/9261504)
