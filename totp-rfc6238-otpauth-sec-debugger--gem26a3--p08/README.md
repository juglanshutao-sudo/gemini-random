# RFC 6238 TOTP & otpauth:// URI 离线安全调试与熵审计器

- **项目 ID**：`totp-rfc6238-otpauth-sec-debugger--gem26a3--p08`
- **所属批次**：`20261230-gem-26a3`（槽位 `P08`）
- **类别**：`C` — 真实运维安全与配置合规审计工具
- **状态**：`已完成 (V3)`
- **独立评审人数**：`1`
- **主入口**：`index.html`

## 简介

零依赖纯 JS 实现 Base32 解码、HMAC-SHA1/SHA256 与 RFC 6238 TOTP 动态截断（通过官方测试向量 T=59 -> 94287082），实时审计 otpauth:// URI 的密钥熵、算法合规、digits/period 合法性与 issuer 缺失，全程 XSS 转义。

## 真实需求证据

真实身份认证开发痛点：排查 MFA/2FA 扫码失败或审计 otpauth:// 二维码配置时，不能把生产密钥粘贴到在线工具，急需纯离线 RFC 6238 向量调试与熵检查器。

## V2 独立评审与 V3 修复复验

独立评审 #1 验证 RFC 6238 向量与 XSS 安全，发现 2 个 MAJOR（SHA512/未知算法静默回退 SHA1、非法 period<=0/NaN 未拦截）；V3 已禁止静默回退并严格校验正整数 period 与 [6,8] digits，通过 Node 实测。

## 权威参考资料

- [RFC 6238 — TOTP: Time-Based One-Time Password Algorithm](https://datatracker.ietf.org/doc/html/rfc6238)
- [RFC 4226 — HOTP: An HMAC-Based One-Time Password Algorithm](https://datatracker.ietf.org/doc/html/rfc4226)
- [Google Authenticator Key Uri Format](https://github.com/google/google-authenticator/wiki/Key-Uri-Format)
