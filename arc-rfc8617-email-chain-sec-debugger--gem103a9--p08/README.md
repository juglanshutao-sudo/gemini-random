# RFC 8617 ARC (Authenticated Received Chain) 邮件转发链安全调试器

- **项目编号**：`arc-rfc8617-email-chain-sec-debugger--gem103a9--p08`
- **所属批次**：`20270102-gem-103a9`（槽位 `P08`）
- **分类**：C（安全审计与实用工程工具）
- **入口文件**：`arc_debugger.py`
- **迭代阶段**：V3（已完成）
- **独立评审数**：1
- **真实需求证据**：是（对应真实工程运维/安全审计痛点）

## 项目简介

面向邮件网关与邮件列表运维的离线 RFC 8617 ARC 头部链安全调试器，解析折叠 RFC 5322 邮件头，严格校验证书链实例序号 1..N 连续性（上限 50）、ARC-Seal/ARC-Message-Signature/ARC-Authentication-Results 三元组完备性、cv 状态机（i=1 必须 none，i>1 禁止 none 且 fail 断链）、SHA-1 弃用告警与 From 头签名覆盖（ARC-001~012），真实需求对应跨转发网关 DMARC/ARC 认证排障。

## V3 评审修复与复验

依据独立评审（Reviewer-B，MINOR）修补实例序号校验，严格拒绝非法 i=0（触发 ARC-002 CRITICAL 并判定链失败，符合 RFC 8617 §4.1 要求 i >= 1），3/3 单元测试及 i=0 回归测试全部通过。

## 权威参照（≥3）

- [RFC 8617 — The Authenticated Received Chain (ARC) Protocol](https://datatracker.ietf.org/doc/html/rfc8617)
- [RFC 8301 — Cryptographic Algorithm and Key Usage Update to DKIM](https://datatracker.ietf.org/doc/html/rfc8301)
- [ARC Specification & Implementation Guide (arc-spec.org)](https://arc-spec.org/)
