# P08 · OAuth 2.0 JAR (RFC 9101) 离线请求对象安全调试与审计工具

- **项目 ID**：`oauth-jar-rfc9101-sec-debugger--gem69r3--p08`
- **所属批次**：`20261231-gem-69r3`（阶段 `V3` · 状态 `已完成`）
- **分类**：C · 自托管安全配置审计与协议防御工具
- **入口文件**：`jar_debugger.py`
- **独立评审人数**：1
- **真实需求证据**：是（面向生产自托管配置/协议安全审计高频痛点）

## 简介

依据 RFC 9101（JWT-Secured Authorization Request）构建的 Python CLI + 纯前端离线调试器，严格校验规范 Base64URL 编码、非对称签名算法白名单、显式 typ=oauth-authz-req+jwt、必需声明、嵌套 request/request_uri 禁止、exp 有效期/jti 防重放、aud 匹配与 request_uri SSRF 防护（JAR-01..JAR-12）。

## 迭代与独立评审记录

- **V0**：完成历史 1,088 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 检出 2 项严重缺陷：index.html 的 render() 未转义直接拼接 innerHTML 存在 DOM XSS；jar_debugger.py 与 index.html 的 SSRF 校验遗漏 CGNAT 100.64/10、0.0.0.0、172.16-31/12、IPv6 及 127.1 简写；另指出 exp=True 布尔绕过、非 dict JSON 负载、signature 规范化与 RFC 7519 aud 数组支持。
- **V3**：在 index.html 新增 escHtml() 彻底消除 DOM XSS 并扩展私网/IPv6 SSRF 正则；jar_debugger.py 新增 socket.inet_aton + ipaddress 全量 SSRF 校验（含 CGNAT/IPv4-mapped IPv6/简写 IPv4）、严格 dict 类型校验、拒绝 bool/NaN exp、校验 signature 规范 Base64URL 及支持 aud 字符串数组；CLI 自测与 Node VM XSS/SSRF 测试全部通过。

## 参考资料

- [IETF RFC 9101 — The OAuth 2.0 Authorization Framework: JWT-Secured Authorization Request (JAR)](https://www.rfc-editor.org/rfc/rfc9101)
- [IETF RFC 7519 — JSON Web Token (JWT)](https://www.rfc-editor.org/rfc/rfc7519)
- [IETF RFC 8725 — JSON Web Token Best Current Practices](https://www.rfc-editor.org/rfc/rfc8725)
