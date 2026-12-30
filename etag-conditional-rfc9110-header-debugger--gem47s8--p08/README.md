# ETag / If-Match（RFC 9110）HTTP 条件请求与弱标签安全调试器

- **项目编号**：`etag-conditional-rfc9110-header-debugger--gem47s8--p08`（Batch `20261231-gem-47s8` · P08）
- **类别**：C — 云原生与 HTTP 协议生产安全审计工具（含真实需求证据）
- **入口文件**：`index.html`
- **独立评审**：1 名独立子智能体只读评审（V2 → V3 闭环修复）

## 项目简介

严格实现 RFC 9110 §8.8.3 与 §13.2.2 的 ETag 强/弱比较调试器，交互演示 If-Match 乐观锁、弱标签 W/ 412 陷阱、If-None-Match 304 缓存再验证与 If-Range 断点续传。

## V3 迭代与评审修复

V3 按独立评审禁止列表中混用通配符 *、修正 etagc 反斜杠非转义解析并区分非法 If-Range 语法，通过全部 Node 边界单元测试。

## 权威参照

- [RFC 9110 §8.8.3: ETag](https://httpwg.org/specs/rfc9110.html#field.etag)
- [RFC 9110 §13.2.2: Precedence of Preconditions](https://httpwg.org/specs/rfc9110.html#precedence)
- [MDN Web Docs: HTTP Conditional Requests](https://developer.mozilla.org/en-US/docs/Web/HTTP/Conditional_requests)
