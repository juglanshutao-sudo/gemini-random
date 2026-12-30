# Accept-Language（RFC 9110 / RFC 4647）BCP 47 语言标签协商调试器

- **项目编号**：`accept-language-rfc4647-negotiation-debugger--gem49u1--p08`（批次 `20261231-gem-49u1` · 槽位 `P08`）
- **类别**：C · 真实需求安全配置审计与协议调试
- **入口文件**：`index.html`
- **当前状态**：已完成（V3） · 独立评审数：1

## 简介
交互式 HTTP Accept-Language 请求头调试器，完整实现 RFC 9110 §12.4.2 q 值 ABNF 校验、RFC 4647 Basic Filtering 前缀匹配/前缀拒绝及 Lookup 逐步回退追踪。

## 真实需求证据
国际化 Web 网关与 CDN（Nginx/Envoy/Next.js）常因错误实现 q=0 前缀拒绝、BCP 47 子标签回退或重复 q 参数校验导致返回错误语种或 406 异常。

## V3 评审修复与验证记录
按评审员 #1 意见修复 Basic Filtering 下 q=0 前缀拒绝（如 en;q=0, *;q=0.5 正确排除 en-US 并匹配 fr-FR），Node VM 实测通过。

## 权威参照
- [RFC 9110 — HTTP Semantics §12.5.4 Accept-Language](https://httpwg.org/specs/rfc9110.html#field.accept-language)
- [RFC 4647 — Matching of Language Tags](https://datatracker.ietf.org/doc/html/rfc4647)
- [MDN — Accept-Language Header](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Accept-Language)
