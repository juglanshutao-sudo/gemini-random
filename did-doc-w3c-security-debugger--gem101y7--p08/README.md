# W3C DID Document 去中心化标识符离线安全调试器

- **项目 ID**：`did-doc-w3c-security-debugger--gem101y7--p08`
- **批次 / 槽位**：`20270102-gem-101y7` / `P08`
- **分类**：C · 安全审计与工程基础设施
- **入口文件**：`index.html`
- **独立评审人数**：1 名
- **真实需求证据**：基于真实开源自托管运维/安全配置误配痛点与官方文档加固清单构建。

## 项目简介

纯离线 W3C DID Core 1.0 文档安全审计与调试器，检测 DID id/@context 规范性、JWK/Multibase 私钥泄露、弱 RSA 模长、悬空密钥引用、跨主体 controller 与不安全 serviceEndpoint。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,600 项目零重叠核查、真实权威参照调研与规格冻结。
- **V1（核心实现与首轮验证）**：完成可运行源码、单元测试/数值核验或 12 种子对照实验。
- **V2（独立评审）**：完成 1 名独立只读评审，形成缺陷与改进清单。
- **V3（修复与复验）**：修复独立评审发现的 HIGH 级 DOM XSS 漏洞（新增 escHtml 转义），补充根节点/JWK 类型守卫、RSA 私钥参数 (dp/dq/qi/oth) 与 privateKey* 字段检测、内嵌 verificationMethod 审计、严格 # 片段解析及数组/对象型 serviceEndpoint 校验。

## 权威参照（≥3）

- [W3C Recommendation: Decentralized Identifiers (DIDs) v1.0](https://www.w3.org/TR/did-core/)
- [RFC 7517: JSON Web Key (JWK)](https://www.rfc-editor.org/rfc/rfc7517)
- [OWASP Cross Site Scripting Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)
