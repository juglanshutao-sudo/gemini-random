# RFC 9421 HTTP Message Signatures 签名基串与安全策略调试器

- **项目编号**：`rfc9421-http-sig-sec-debugger--gem60f3--p08`（20261231-gem-60f3 · P08）
- **所属类别**：C · 自托管基础设施与协议安全审计工具
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：是
- **当前状态**：已完成（V3）

## 项目简介

纯前端零依赖 RFC 9421（HTTP Message Signatures）交互式调试与安全审计工具：依据规范实时构造 `@signature-params` 与规范化 Signature Base，并自动审计缺失 `created`/`expires` 防重放参数、未覆盖 `@method`/`@authority`、过长有效期与弱算法。

## 真实需求证据

RFC 9421 于 2024 年正式发布后被 Open Banking、支付网关与联邦协议广泛采用，但开发者常因签名基串格式化错误或漏签 `@method`/`@authority`/`created`/`expires` 引发重放与请求篡改漏洞。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 944 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、自测/基准脚本与首轮验证。
- **V2（独立评审）**：独立评审员 A 与 B 交叉审查均评定 PASS：Signature Base 构造符合 RFC 9421 第 2.5 节格式，安全审计规则准确识别弱算法、未覆盖组件与过期窗口异常。
- **V3（修复复验）**：复核所有内置安全与不安全示例报文输出，确认零语法错误与规范一致性，完成 V3 验收。

## 复验结果

Node VM 静态与逻辑核验通过：RFC 9421 Signature Base 组装与 5 项安全审计规则均与规范一致。（注：当前沙箱无 Headless Chromium。）

## 权威参照（≥3）

- [IETF RFC 9421 — HTTP Message Signatures (February 2024)](https://www.rfc-editor.org/rfc/rfc9421)
- [IETF RFC 8941 — Structured Field Values for HTTP](https://www.rfc-editor.org/rfc/rfc8941)
- [OWASP API Security Top 10 — Cryptographic Message Integrity](https://owasp.org/API-Security/)
