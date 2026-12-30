# Webhook HMAC-SHA256 与防重放安全调试器 (`webhook-hmac-replay-sec-debugger--gem25f2--p08`)

- **批次**：`20261230-gem-25f2`（槽位 `P08`）
- **类别**：`C` — 开发者安全审计与工程工具
- **入口文件**：`index.html`
- **独立评审人数**：1 名
- **真实需求证据**：Stripe/GitHub/Shopify Webhook 集成中高频出现签名验证绕过、时间窗口未校验重放攻击及前端调试工具 XSS 漏洞的真实开发痛点。

## 简介
纯 JS 实现 RFC 6234/2104 HMAC-SHA256 Webhook 签名验签与安全审计台，内置常量时间比对、时间戳重放窗口检测、SHA-1/MD5 降级攻击拦截、重复 t= 注入检测及 XSS 安全转义。

## V0–V3 迭代与复验记录
- **V0**：完成与历史 384 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：完成可运行原型、自动化自检/数值验证脚本。
- **V2**：接受 1 名独立子智能体只读代码与方法学审查。
- **V3**：V2 评审 #1 使用 Python hmac 与 RFC 4231 TC2 交叉验证哈希输出完全一致，并确认 escapeHtml 防护 XSS 有效（PASS）。

## 参考资料
- [RFC 2104: HMAC: Keyed-Hashing for Message Authentication](https://datatracker.ietf.org/doc/html/rfc2104)
- [RFC 4231: Identifiers and Test Vectors for HMAC-SHA-256](https://datatracker.ietf.org/doc/html/rfc4231)
- [Stripe Webhook Signature Verification Guide](https://docs.stripe.com/webhooks/signature)
