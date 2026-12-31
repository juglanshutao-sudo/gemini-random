# P08 · COSE (RFC 9052) Sign1 CBOR 头部与安全边界交互调试器

- **项目 ID**：`cose-rfc9052-sign1-header-sec-debugger--gem70s4--p08`
- **所属批次**：`20261231-gem-70s4`（阶段 `V3` · 状态 `已完成`）
- **分类**：C · 真实需求安全配置审计、协议调试与工程工具
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：是

## 项目概述

纯前端零依赖 RFC 9052 COSE_Sign1 CBOR 二进制结构解析与安全审计交互调试器，内置完整 CBOR 解码器与 10 条合规审计规则（Tag 18 校验、protected/unprotected 互斥、crit 放置与非空数组校验、算法降级/弱算法检测、签名长度校验、重复键冲突检测与 Detached Payload 提示）。

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,104 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 NEEDS_FIX：指出 escHtml 漏转义单引号、奇数长度十六进制误落入 Base64 解码、CBOR map 使用普通对象存在原型与重复键/类型冲突覆盖风险，以及未校验 protected crit 为非空数组。
- **V3**：补齐 &#39; 转义、显式拒绝奇数长度 hex、改用 Object.create(null) 并新增 COSE-009 重复/冲突键检测及 COSE-005 crit 非空数组校验；Node 回归测试全通过。

## 权威参考参照

- [IETF RFC 9052 — CBOR Object Signing and Encryption (COSE): Structures and Process](https://www.rfc-editor.org/rfc/rfc9052)
- [IETF RFC 8949 — Concise Binary Object Representation (CBOR)](https://www.rfc-editor.org/rfc/rfc8949)
- [IANA COSE Algorithms & Header Parameters Registry](https://www.iana.org/assignments/cose/cose.xhtml)
