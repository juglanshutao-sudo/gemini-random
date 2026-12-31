# WebAuthn / FIDO2 AuthenticatorData 离线字节与标志位调试器

- **项目 ID**：`webauthn-authdata-flags-sec-debugger--gem59e2--p08`
- **所属批次**：`20261231-gem-59e2`（P08）
- **分类**：C · 自托管配置与前端安全离线审计工具
- **入口文件**：`index.html`
- **阶段状态**：`V3`（已完成）

## 简介与实测结果

纯离线单页前端安全调试工具，逐字节解析 W3C WebAuthn Level 2/3 `AuthenticatorData`（严格支持 Hex / Base64 / Base64URL），拆解 32B `rpIdHash`、8-bit `Flags`（UP/UV/BE/BS/AT/ED/RFU）、32-bit `signCount` 与 `AttestedCredentialData`（AAGUID/credId），并自动审计 `UP=0`、`BS=1/BE=0`、`RFU!=0` 与 `ED=1` 空扩展等协议违规。

## 真实需求证据

实现 Passkey / FIDO2 服务端校验的工程师在排查不同平台认证器（iCloud Keychain、Google Password Manager、YubiKey）返回的 `authenticatorData` 时，常需离线核验 `BE/BS` 组合合法性、`UP/UV` 标志位及 `signCount` 行为而不能把线上凭据字节粘贴至公网在线解码站。

## 迭代记录（V0–V3）

- **V0**：完成历史 928 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：独立评审员 B 审核 PASS_WITH_FIXES：指出奇数长度 Hex 会落入 Base64 分支、未剥离已有 `=` 填充可能导致异常、应检查 `ED=1` 但无扩展字节的情形，并对报错信息做 HTML 转义。
- **V3**：重构 `decodeInput()` 严格校验奇数 Hex 与 Base64/Base64URL 字符及长度、新增 `ED=1` 空扩展 `HIGH` 告警与 `escHtml()` 转义；Node VM 复验全部边界用例通过。

## 权威参照（≥ 3 项）

- [W3C Web Authentication (WebAuthn) Level 3 — Authenticator Data](https://w3c.github.io/webauthn/#sctn-authenticator-data)
- [FIDO Alliance — Passkeys & Backup Eligibility/State (BE/BS) Guidance](https://fidoalliance.org/passkeys/)
- [MDN Web Docs — Web Authentication API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Authentication_API)
