# P06 · NetBird 零信任 VPN (management.json) 安全配置审计器

- **项目 ID**：`netbird-management-json-sec-auditor--gem71t5--p06`
- **所属批次**：`20261231-gem-71t5`（阶段 `V3 已完成`）
- **类别**：C · 真实需求安全配置审计、协议调试与工程工具
- **入口文件**：`audit_netbird.py`
- **独立评审数**：1

## 项目简介

面向真实自托管 WireGuard 零信任 VPN 平台 NetBird 的 management.json 静态安全审计器，检测弱 DataStoreEncryptionKey、明文 Signal（http/ws）与 Relay（rel://）、静态弱 TURN/Relay 密钥、明文 OIDC AuthIssuer/AuthKeysLocation 及弱 IdP ClientSecret。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,120 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能、自测脚本或多基线实验实现与首轮验证。
- **V2**：独立评审员 B 评 PASS_WITH_FIXES：指出 Signal.Protocol/TURNConfig.Turns 缺少类型保护、TimeBasedCredentials 字符串 'false' 会被误判为真值、未检测 ws 与 rel:// 明文协议及 Relay.Secret 表达式冗余。
- **V3**：增加字符串与列表类型保护，严格要求 TimeBasedCredentials is True，新增 ws 与 rel:// 明文检测并简化 Relay.Secret 提取；--self-test（含边界用例）100% 通过。

## 权威参照

- [NetBird Official Documentation — Self-Hosting & management.json](https://docs.netbird.io/selfhosted/selfhosted-guide)
- [NetBird GitHub Repository (netbirdio/netbird)](https://github.com/netbirdio/netbird)
- [RFC 8656 — Traversal Using Relays around NAT (TURN) Security Considerations](https://datatracker.ietf.org/doc/html/rfc8656)
