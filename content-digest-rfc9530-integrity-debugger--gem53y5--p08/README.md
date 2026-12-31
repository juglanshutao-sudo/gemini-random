# RFC 9530 Content-Digest / Repr-Digest 完整性头调试器

- **项目编号**：`content-digest-rfc9530-integrity-debugger--gem53y5--p08`（P08 / 批次 `20261231-gem-53y5`）
- **分类**：C · 真实需求驱动的工程安全审计与协议调试
- **入口文件**：`index.html`
- **独立评审数**：1

## 项目摘要

零依赖纯前端 RFC 9530 Content-Digest / Repr-Digest / Want-Content-Digest 结构化字段调试器，内置纯 JS FIPS 180-4 SHA-256 实时比对与废弃算法（md5/sha）告警，全量输出转义防 XSS。

## 真实需求证据

IETF RFC 9530（2024）正式取代旧版 RFC 3230 Digest 头，API 网关与 HTTP Message Signatures（RFC 9421）开发者急需离线解析 RFC 8941 Byte Sequence 字典并校验 SHA-256 摘要与协商偏好的调试工具。

## 迭代记录（V0—V3）

1. **V0**：完成历史 832 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值实验验证。
3. **V2**：组织 1 名独立只读评审员审查代码、边界条件与统计公平性。
4. **V3**：采纳独立评审员 B 意见：支持 RFC 8941 成员参数（;param=val）、拦截非法 base64 不再入表、补齐 Want-Content-Digest 偏好值（含 pref=0 禁用冲突）联动校验，Node VM 复验通过。

## 权威参照（≥ 3 项）

- [IETF RFC 9530 — Digest Fields](https://www.rfc-editor.org/rfc/rfc9530)
- [IETF RFC 8941 — Structured Field Values for HTTP](https://www.rfc-editor.org/rfc/rfc8941)
- [IANA HTTP Digest Algorithm Values Registry](https://www.iana.org/assignments/http-digest-hash-alg/)
