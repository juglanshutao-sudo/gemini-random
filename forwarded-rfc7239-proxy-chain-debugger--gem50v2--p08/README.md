# HTTP Forwarded (RFC 7239) 反向代理链解析与防 IP 伪造调试器

- **批次 / 槽位**：`20261231-gem-50v2` / `P08`
- **类别**：C · 真实需求安全配置审计与协议调试
- **状态**：已完成（V3）
- **独立评审数**：1
- **入口文件**：`index.html`

## 简介
严格实现 RFC 7239 引号/转义感知拆分、IPv6 强制引号校验、重复参数拦截与右向左 trustedHops 客户端真实 IP 提取，防范客户端注入伪造 Forwarded 头部。

## V3 独立评审修复与复验
修复独立评审 #1 检出的 [HIGH] XSS 注入（新增 escHtml 全量转义）、修复 token 字符类 +-. 误放行逗号漏洞，并在 trustedHops > 链长时保守回退至 peerIp 并告警。

## 权威参照
- [IETF RFC 7239 — Forwarded HTTP Extension](https://datatracker.ietf.org/doc/html/rfc7239)
- [MDN Web Docs — Forwarded HTTP Header](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Forwarded)
- [OWASP HTTP Request Smuggling & Proxy Trust Prevention](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html)
