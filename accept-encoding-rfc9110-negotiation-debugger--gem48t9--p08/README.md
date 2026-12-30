# Accept-Encoding（RFC 9110）HTTP 内容压缩协商调试器

- **项目编号**：`accept-encoding-rfc9110-negotiation-debugger--gem48t9--p08`（Batch 48 / `20261231-gem-48t9` / `P08`）
- **类别**：C. 真实需求安全审计与协议调试工具
- **入口文件**：`index.html`
- **探索研发**：否 | **真实需求证据**：是 | **独立评审数**：1

## 项目简介

严格遵循 RFC 9110 §12.4.2 与 §12.5.3 的 HTTP Accept-Encoding 内容协商调试器，支持 qvalue 三位小数语法校验、通配符 *、隐式 identity 回退与 406/400 诊断追踪。

## V0—V3 迭代与评审修复记录

- **V0**：检索历史 752 项作品目录确认零主题重叠，在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型与对应验证脚本/12 种子对照实验。
- **V2**：接受 1 名独立只读评审员审计。
- **V3**：采纳独立评审 #1 修复：对单项重复 q= 参数返回 400 Bad Request、记录重复编码覆盖警告、并将隐式 identity 展示为 implicit fallback，通过 Node VM 边界单测。

## 真实权威参照

- [RFC 9110 §12.5.3: Accept-Encoding](https://www.rfc-editor.org/rfc/rfc9110#section-12.5.3)
- [RFC 9110 §12.4.2: Quality Values](https://www.rfc-editor.org/rfc/rfc9110#section-12.4.2)
- [MDN Web Docs: Accept-Encoding Header](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Accept-Encoding)
