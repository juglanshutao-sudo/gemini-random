# RFC 7638 JWK Thumbprint 规范序列化与密钥安全调试器

- **项目 ID**：`jwk-thumbprint-rfc7638-sec-debugger--gem77z2--p08`
- **所属批次**：`20270101-gem-77z2`（槽位 `P08`）
- **类别**：`C` — 自托管与DevSecOps配置安全审计
- **属性标签**：真实需求证据
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

遵循 RFC 7638 与 RFC 7517 的 JWK Thumbprint 离线浏览器调试器与 Python 验证器，支持 RSA/EC/OKP/oct 必填成员字典序规范化、SHA-256 Base64url 指纹计算（通过 RFC 7638 §3.1 官方向量 `NzbLsXh8uDCcd-6MNwXF4W_7noWXFZAfHkxZsRGC9Xs`）及私钥泄露/弱密钥检测。

## 真实需求证据

OIDC、ACME (Let's Encrypt) 与 OAuth 2.0 DPoP 开发集成中极易因 JWK 字段顺序错误、误把可选字段或私钥参数（d/p/q）纳入 Thumbprint 哈希或暴露弱 RSA/oct 密钥导致验签失败与凭据泄露。

## V0–V3 迭代记录

- **V0**：需求立项、架构设计与参照调研
- **V1**：核心功能/实验脚本与可视化原型实现
- **V2**：自动化单测/12种子基准实验、图表检查与独立评审
- **V3**：独立评审复核 RFC 7638 §3.1 官方测试向量完全一致且 3 类高危私钥/弱参数告警准确，完成 V3 归档与 Node JS 语法校验。

## 权威参照（≥ 3）

- [RFC 7638 — JSON Web Key (JWK) Thumbprint](https://datatracker.ietf.org/doc/html/rfc7638)
- [RFC 7517 — JSON Web Key (JWK)](https://datatracker.ietf.org/doc/html/rfc7517)
- [RFC 8037 — CFRG Elliptic Curve Diffie-Hellman (ECDH) and Signatures in JOSE (OKP)](https://datatracker.ietf.org/doc/html/rfc8037)
