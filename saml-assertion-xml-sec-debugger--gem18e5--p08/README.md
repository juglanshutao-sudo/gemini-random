# SAML 2.0 Assertion XML 安全审计与 XSW 风险调试器

- **项目 ID**：`saml-assertion-xml-sec-debugger--gem18e5--p08`
- **所属批次**：`20261230-gem-18e5`（槽位 `P08`）
- **类别**：`C` — DevSecOps 与工程安全审计
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`
- **真实需求证据**：企业 SSO 集成排查 SAML 2.0 断言时，将生产 Token 粘贴至在线解码站存在严重凭据泄露风险，且 XSW、重复 ID 与 SHA-1 降级漏洞需纯离线本地审计。

## 项目简介

纯浏览器本地零上传 SAML 2.0 Response/Assertion XML 安全调试工具（支持 Base64 自动解码），检测 XML Signature Wrapping (XSW)、重复 ID、弱签名算法（SHA-1）、时间窗口倒置/过期与缺失 Audience 限制。

## 使用与验证

在浏览器中打开 `index.html`，粘贴 SAML XML 或 Base64 编码的 SAMLResponse，点击分析或加载内置安全/高危样例。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 272 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-18e5。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #1（MAJOR）：V1 中 Date.parse 遇到非法时间戳返回 NaN 导致静默跳过；已过期断言仅报 warn 而非 err；未校验 NotBefore > NotOnOrAfter 时间窗倒置；未校验 ds:Reference URI 为空或指向重复 ID 引发的 XSW 攻击面。
- **V3**：补齐 Number.isNaN 日期解析报错、已过期断言升级为 err、新增时间窗倒置检测以及 ds:Reference 空 URI/重复 ID 引用校验，并通过 Node.js 语法核验。

## 权威参照（≥3）

- [OASIS SAML 2.0 Core Specification (Assertions and Protocols)](https://docs.oasis-open.org/security/saml/v2.0/saml-core-2.0-os.pdf)
- [Somorovsky et al. (2012) — On Breaking SAML: Be Whoever You Want to Be (USENIX Security)](https://www.usenix.org/conference/usenixsecurity12/technical-sessions/presentation/somorovsky)
- [OWASP SAML Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/SAML_Security_Cheat_Sheet.html)
