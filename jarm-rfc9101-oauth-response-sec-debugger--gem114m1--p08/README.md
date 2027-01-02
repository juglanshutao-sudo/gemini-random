# OAuth 2.0 JARM (JWT Secured Authorization Response Mode) 离线安全调试器

- **项目 ID**: `jarm-rfc9101-oauth-response-sec-debugger--gem114m1--p08`
- **所属批次**: `20270102-gem-114m1`（槽位 `P08`）
- **分类**: C. 安全配置审计与协议调试工具
- **当前状态**: 已完成（`V3`，独立评审 1 份）

## 简介与核心验证

浏览器端离线 OAuth 2.0 JARM 授权响应 JWT 审计与安全调试工具，严格校验 3 段紧凑 JWS 结构、非对称算法白名单（禁止 none/HS*/未知算法）、内联 jwk/jku 注入、iss/aud 防 Mix-Up 绑定、exp/nbf/iat 时间窗、code/error 互斥及 state 防 CSRF 匹配。

## 真实需求证据

真实安全工程需求：FAPI 2.0 与金融级 OAuth 2.0 集成中，JARM 令牌常因 alg 降级、iss/aud 校验疏漏或前端调试工具自身 DOM XSS 引发 Mix-Up 与令牌窃取风险。

## 运行与验证

在浏览器中打开 `index.html`

## V0–V3 迭代记录

- **V0**: 完成历史 1,808 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**: 完成核心源码、自测验证脚本及探索实验图表。
- **V2**: 完成 1 名独立只读子智能体评审。
- **V3**: 依据独立评审 #2 重大安全意见，修复渲染层 DOM XSS 漏洞（引入 escHtml 转义）、补齐非对称算法白名单、严格 Base64URL 签名长度模 4 校验、iss/aud 类型守卫、有限数值 exp/nbf/iat 校验及 hasOwnProperty code/error 互斥判定，经 Node VM 回归验证全通过。

## 权威参照

- [OpenID Foundation — Financial-grade API: JWT Secured Authorization Response Mode (JARM)](https://openid.net/specs/oauth-v2-jarm.html)
- [RFC 9101 — The OAuth 2.0 Authorization Framework: JWT-Secured Authorization Request (JAR)](https://www.rfc-editor.org/rfc/rfc9101)
- [RFC 8725 — JSON Web Token Best Current Practices](https://www.rfc-editor.org/rfc/rfc8725)
