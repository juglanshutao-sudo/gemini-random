# OpenID Connect (.well-known/openid-configuration) 离线安全审计与调试器

- **批次编号**：`20270102-gem-102z8`（`P08` / `gem102z8`）
- **项目目录**：`oidc-discovery-wellknown-sec-debugger--gem102z8--p08`
- **分类**：`C` — 真实需求安全审计与工程工具
- **入口文件**：`index.html`
- **独立评审数**：1
- **当前阶段**：`V3`（已完成）
## 项目简介

零依赖纯浏览器离线 OIDC Discovery 元数据安全审计器，支持粘贴 JSON 一键对照 OpenID Connect Discovery 1.0 与 RFC 9700（OAuth 2.0 Security Best Current Practice）执行多维度合规评分、端点主机一致性校验与修复清单导出。

## 真实需求证据

真实身份认证工程痛点：企业在对接 IdP（Keycloak/Auth0/Okta/Entra ID）的 /.well-known/openid-configuration 元数据时，常忽视 implicit/password 废弃授权流、缺失 PKCE S256、允许 plain/none 签名算法、HTTP 非加密端点或 issuer 域名不一致等 RFC 9700 违例。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,616 项目零重叠查重与 3 份真实权威参照锚定。
- **V1（核心实现）**：实现完整可运行交付物与可复现验证脚本/自测集。
- **V2（独立评审）**：由 1 名独立只读子智能体逐行核查代码与结果。
- **V3（修复与复验）**：根据独立评审（Reviewer-B）将 PKCE 与 grant_types 检查改为大小写不敏感匹配，在 response_types_supported 中显式捕获 id_token 隐式流风险，并对端点主机名执行末尾点号（trailing-dot）归一化。

## 运行与复验方式

```bash
在浏览器打开 index.html 或使用 Node VM 加载测试内置不安全/加固 OIDC Discovery 预设。
```

## 权威参照（References）

- [OpenID Connect Discovery 1.0 incorporating errata set 2](https://openid.net/specs/openid-connect-discovery-1_0.html)
- [IETF RFC 9700 — Best Current Practice for OAuth 2.0 Security](https://datatracker.ietf.org/doc/html/rfc9700)
- [IETF RFC 7636 — Proof Key for Code Exchange (PKCE)](https://datatracker.ietf.org/doc/html/rfc7636)
