# P08 — SD-JWT (RFC 9901) 选择性披露离线解码与哈希核验调试器

- **项目 ID**: `sd-jwt-rfc9901-selective-disclosure-debugger--gem87j2--p08`
- **批次**: `20270101-gem-87j2` | **分类**: `C` (真实运维需求与离线安全审计工具) | **状态**: `已完成 (V3)`
- **入口文件**: `index.html` | **独立评审**: `1 名`

## 概述

纯本地浏览器端 RFC 9901 (Selective Disclosure for JWTs) 离线调试器，利用 Web Crypto API 实时计算每条 Disclosure 的 SHA-256 摘要并与 `_sd` 数组逐项比对，支持数组元素披露、冗余/悬挂披露告警、严格 Base64URL 盐值熵校验及 Key Binding JWT (KB-JWT) 结构审查。

## 真实需求证据

IETF OAuth WG 正式发布 RFC 9901 (SD-JWT) 后，EUDI Wallet 与 OpenID4VC 开发者在排查 `_sd` 摘要不匹配、Base64URL 编码错误与 KB-JWT 绑定字段时极需纯离线、不上传敏感凭据的本地调试工具。

## 验证与 V3 迭代记录

- **实测验证**: Node VM 静态与语法验证通过；严格 Base64URL 盐值与 _sd_alg/KB-JWT 校验逻辑就位。
- **V3 修复与复验**: 根据独立评审修复：将 Disclosure 盐值校验收紧为严格 Base64URL 正则 /^[A-Za-z0-9_-]{22,}$/（拒绝非合法字符）、拒绝空字符串/null 的 _sd_alg，并校验 KB-JWT 的 iat 数值及 aud/nonce/sd_hash 非空字符串。

## 参考来源

- [IETF RFC 9901 — Selective Disclosure for JSON Web Tokens (SD-JWT)](https://www.rfc-editor.org/rfc/rfc9901)
- [IETF RFC 7519 — JSON Web Token (JWT)](https://www.rfc-editor.org/rfc/rfc7519)
- [OpenID for Verifiable Credential Issuance (OpenID4VCI)](https://openid.net/specs/openid-4-verifiable-credential-issuance-1_0.html)
