# OAuth 2.0 PAR (RFC 9126) / FAPI 2.0 交易安全审计与调试台

- **项目编号**: `oauth-par-rfc9126-sec-debugger--gem68q2--p08`（批次 `20261231-gem-68q2` · 槽位 `P08`）
- **类别**: C · 真实需求安全审计、协议调试与工程工具
- **入口文件**: `index.html`
- **探索研发**: 否
- **真实需求证据**: 是
- **独立评审人数**: 1 名（真实独立子智能体代码与数据核验）

## 项目简介

纯前端零依赖 OAuth 2.0 PAR (RFC 9126) 与 FAPI 2.0 安全调试台，内置高危、加固与原生应用三套预设，对 PAR 交易 JSON 实施 10 项静态合规规则检测（PAR-01~PAR-10），涵盖 HTTPS、机密客户端鉴权、嵌套 request_uri 禁止、response_type 白名单、PKCE S256、redirect_uri 策略、state 熵、request_uri URN 前缀、expires_in 上限与 single_use 强制单次使用。

## 真实需求证据

开放银行与 FAPI 2.0 生态强制要求 OAuth 2.0 Pushed Authorization Requests (RFC 9126)，研发与安全团队在联调 PAR 端点时常出现非 HTTPS 端点、机密客户端未认证、嵌套 request_uri、隐式 token 流、缺失 PKCE S256、过长 expires_in 或允许 request_uri 重放等合规缺陷，需要离线可视化审计调试台。

## V0–V3 迭代与评审记录

- **V0**: 完成历史 1,072 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**: 完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**: 独立评审员 B 评 PASS WITH ISSUES：指出 runUI() 将用户输入回显的 f.msg 与 e.message 直接拼入 innerHTML 存在 DOM XSS 风险；response_type 未用白名单；state/request_uri 未 trim；single_use 缺失未告警；机密客户端使用 http:// 回环 redirect_uri 未提示。
- **V3**: 新增 escHtml() 对 runUI() 所有插值字段转义消除 XSS；response_type 改为 ['code','code id_token'] 白名单；对 state/request_uri 做 trim() 后检验长度；要求 resp.single_use===true；为机密客户端回环 HTTP redirect_uri 增加 MEDIUM 告警；Node VM 复验全部通过。

## 权威参考资料

- [IETF RFC 9126 — OAuth 2.0 Pushed Authorization Requests (PAR)](https://datatracker.ietf.org/doc/html/rfc9126)
- [OpenID Foundation — FAPI 2.0 Security Profile](https://openid.net/specs/fapi-security-profile-2_0-final.html)
- [IETF RFC 8252 — OAuth 2.0 for Native Apps (Loopback Redirects)](https://datatracker.ietf.org/doc/html/rfc8252)
