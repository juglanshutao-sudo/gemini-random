# WebFinger (RFC 7033) JRD 响应与 OIDC 发现安全调试器

- **项目编号**：`webfinger-rfc7033-jrd-sec-debugger--gem75x9--p08`（Batch `20270101-gem-75x9` / `P08`）
- **类别**：C · 自托管配置与协议离线安全审计工具
- **入口文件**：`index.html`
- **独立评审**：1 名独立评审员已完成审阅并复验通过（V3）

## 项目简介

浏览器端离线 WebFinger (RFC 7033) 与 OpenID Connect Discovery 响应安全调试器，实时校验 HTTPS 传输、resource 参数格式、application/jrd+json 媒体类型、CORS 策略、严格 URI subject 匹配及 OIDC issuer 必须为无查询/片段的 https:// 链接等 12 项规则。

## 真实需求证据

Mastodon/ActivityPub 联邦实例与企业 OIDC SSO 依赖 `/.well-known/webfinger` 进行身份发现；配置错误的 Content-Type、缺失 subject 绑定或非 HTTPS/带参数的 issuer 链接会直接导致联邦故障与登录劫持。

## V0–V3 迭代记录

- **V0**：完成历史 1,184 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 NEEDS_FIX：指出 subject 仅用 `includes(':')` 会放行非法 `":"` 字符串，且 OIDC issuer 仅阻断 `http:` 未阻断 `mailto:` / `acct:` 等非 https 协议。
- **V3**：将目录规范归位至仓库根目录；subject 改用 RFC 3986 方案正则 `/^[a-zA-Z][a-zA-Z0-9+.-]*:\S+$/`，OIDC issuer 改为强制 `lu.protocol === 'https:'`，通过 Node VM 边界回归验证（WF-008/WF-012 精准触发）。

## 权威参考资料

- [IETF RFC 7033 — WebFinger](https://datatracker.ietf.org/doc/html/rfc7033)
- [OpenID Connect Discovery 1.0 — Issuer Discovery via WebFinger](https://openid.net/specs/openid-connect-discovery-1_0.html)
- [IETF RFC 3986 — Uniform Resource Identifier (URI): Generic Syntax](https://datatracker.ietf.org/doc/html/rfc3986)
