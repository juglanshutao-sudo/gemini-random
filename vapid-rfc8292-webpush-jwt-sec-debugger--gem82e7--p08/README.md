# VAPID (RFC 8292) Web Push JWT 离线安全诊断器

- **项目编号**：`vapid-rfc8292-webpush-jwt-sec-debugger--gem82e7--p08`
- **所属批次**：`20270101-gem-82e7`（槽位 `P08`，类别 `C`）
- **入口文件**：`index.html`
- **独立评审人数**：1
- **真实需求证据**：Web Push 开发者在对接 FCM/Mozilla/Apple Push 网关时常因 aud 附带路径/userinfo、exp 超过 24h 或公钥编码错误遭遇 401/403 拒签，且在线 JWT 调试器存在私钥/令牌泄露风险。

## 简介

纯前端零外发离线 Web Push VAPID（RFC 8292）Authorization 请求头解析与安全诊断器，逐项核验 Base64URL 编码、ES256 签名算法头、65 字节未压缩 P-256 公钥（0x04 前缀）、aud Origin 合法性、exp 24 小时上限及 sub 联系方式格式。

## 迭代与独立评审复验（V0–V3）

- **V0**：完成立项登记、文献/需求对照与原型骨架搭建。
- **V1**：完成核心实现与首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审员代码与实验审查。
- **V3**：Reviewer-B 检出两项主要缺陷：outF.innerHTML 未转义不可信 claim 存在 DOM XSS、VAPID-008 正则未拦截 userinfo（https://user@host）→ V3 已增加 HTML 实体转义 escHtml() 并改用 new URL(aud) 严格拒绝 userinfo/路径/查询串/尾斜杠，Node VM 复验通过。

## 参考资料

- [IETF RFC 8292 — Voluntary Application Server Identification (VAPID) for Web Push](https://datatracker.ietf.org/doc/html/rfc8292)
- [IETF RFC 8030 — Generic Event Delivery Using HTTP Push](https://datatracker.ietf.org/doc/html/rfc8030)
- [MDN Web Docs — Push API](https://developer.mozilla.org/en-US/docs/Web/API/Push_API)
