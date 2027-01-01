# OAuth 2.0 (RFC 8414) 授权服务器元数据安全调试器

- **项目编号**：`oauth-rfc8414-as-metadata-sec-debugger--gem81d6--p08`
- **所属批次**：`20270101-gem-81d6`（槽位 `P08`，类别 `C`）
- **主入口**：`index.html`
- **独立评审数**：1
- **状态**：已完成

## 项目简介

纯前端交互式 /.well-known/oauth-authorization-server JSON 安全审计器，依据 RFC 8414 与 OAuth 2.0 Security BCP (RFC 9700) 校验 issuer 合规性、全端点 HTTPS 强制、禁用 Implicit/ROPC 遗留授权、PKCE S256 强制及弱签名算法检出。

## 真实需求证据

企业自建或集成 OAuth 2.0 / OIDC 授权服务器时，/.well-known/oauth-authorization-server 元数据常遗留已废弃的 implicit/password 授权类型、缺失 PKCE S256 或混入 HTTP 端点，安全团队需要零后端离线校验工具快速定位 RFC 8414/9700 合规缺口。

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：完成核心功能、规则集或 12 种子基准实验实现与首轮自测。
- **V2**：完成 1 名独立评审员代码与实验审查。
- **V3**：Reviewer-B 指出空对象 {} 误判 100 分、issuer 尾部裸 ?/# 未检出及缺失 registration_endpoint / device_authorization_endpoint HTTPS 检查 → V3 全部修复并通过 Node VM 专项回归验证。

## 权威参考资料

- [IETF RFC 8414 — OAuth 2.0 Authorization Server Metadata](https://datatracker.ietf.org/doc/html/rfc8414)
- [IETF RFC 9700 — Best Current Practice for OAuth 2.0 Security](https://datatracker.ietf.org/doc/html/rfc9700)
- [IETF RFC 7636 — Proof Key for Code Exchange (PKCE)](https://datatracker.ietf.org/doc/html/rfc7636)
