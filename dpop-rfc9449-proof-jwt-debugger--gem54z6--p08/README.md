# OAuth 2.0 DPoP (RFC 9449) Proof JWT 离线调试与审计器

- **项目编号**：`dpop-rfc9449-proof-jwt-debugger--gem54z6--p08`
- **所属批次**：`20261231-gem-54z6`（槽位 `P08`）
- **分类**：C · 真实需求驱动的工程安全审计与协议调试
- **当前阶段**：`V3`（已完成）
- **独立评审份数**：`1`
- **入口文件**：`index.html`

## 项目简介

零依赖浏览器端 OAuth 2.0 DPoP Proof JWT 结构审计与调试器，纯 JS 实现 RFC 7638 JWK Thumbprint (jkt) 与 SHA-256 Access Token Hash (ath)，严格校验 typ/alg/私钥泄漏(d)/htm/htu 去查询规范化/iat 与空签名。

## 验证与复测结果

- Node VM + crypto 精确比对：jkt 与 ath 逐字节一致，valid_errs=0，多违规样本 bad_errs=8。

## 迭代与评审修复记录

- **V0**：完成历史 848 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能/算法实现、自测与基准实验。
- **V2**：组织 1 名独立只读评审员进行源码、边界与统计审计。
- **V3**：采纳独立评审员 B 意见并结合 RFC 9449 §4.2 实测：实现 expHtu 自动剥离 ?query/#fragment、拒绝 len%4===1 非法 Base64URL 与 JSON 数组、强化 iat 有限正数校验，并在签名段为空时继续完整报告所有头部/载荷违规（V3 复测 valid=0, bad=8）。

## 权威参照

- [IETF RFC 9449 — OAuth 2.0 Demonstrating Proof of Possession (DPoP)](https://datatracker.ietf.org/doc/html/rfc9449)
- [IETF RFC 7638 — JSON Web Key (JWK) Thumbprint](https://datatracker.ietf.org/doc/html/rfc7638)
- [IETF RFC 7515 — JSON Web Signature (JWS)](https://datatracker.ietf.org/doc/html/rfc7515)
