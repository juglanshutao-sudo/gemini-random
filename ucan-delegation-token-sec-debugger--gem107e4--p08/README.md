# UCAN v0.10.0 能力委托令牌离线安全调试器

- **项目 ID**：`ucan-delegation-token-sec-debugger--gem107e4--p08`
- **批次 / 槽位**：`20270102-gem-107e4` / `P08`
- **类别**：`C`（实用工程安全审计与工具）
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

100% 离线运行的 UCAN v0.10.0 JWT 能力委托安全调试器（15 条规则 UCAN-001~015），校验非对称算法白名单（EdDSA/ES256/RS256）、W3C DID 格式、有效期/nbf 窗口、nonce 防重放、prf 证明链数组与通配符能力衰减。

## 真实需求证据

去中心化存储与本地优先应用（Storacha/web3.storage、Fission、Bluesky/ATProto 生态）在签发 UCAN JWT 委托链时常出现 `alg: none`/对称算法误用、无限期 `exp`、通配符 `with: '*'`/`can: 'crud/*'` 过度授权及缺少 `nnc` 重放保护。

## 迭代记录（V0–V3）

- **V0**：完成全历史 1,696 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并通过初始单元测试/实验运行。
- **V2**：完成 1 名独立只读子智能体深度评审。
- **V3**：应用 Reviewer-B 修复：修正 `SAMPLE_STRONG.exp`（由 1893456000 调整为 1800864000，确保 0 告警通过）、增加 `null`/数组 JSON 守护、改为非对称算法白名单、收紧 W3C DID 正则、新增 `UCAN-014`（nbf 未生效）与 `UCAN-015`（prf 类型校验）及前缀通配 `with` 检测；Node VM 复验通过。

## 权威参照（References）

- [UCAN Specification v0.10.0 (ucan-wg/spec)](https://github.com/ucan-wg/spec)
- [W3C Decentralized Identifiers (DIDs) v1.0](https://www.w3.org/TR/did-core/)
- [RFC 7519: JSON Web Token (JWT)](https://datatracker.ietf.org/doc/html/rfc7519)
