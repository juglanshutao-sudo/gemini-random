# W3C SRI 子资源完整性哈希计算与 HTML 安全审计调试器

- **项目 ID**：`sri-subresource-integrity-sec-debugger--gem63j6--p08`
- **所属批次**：`20261231-gem-63j6`（槽位 `P08`）
- **类别**：C · 真实需求安全配置审计与协议调试器
- **入口文件**：`index.html`
- **独立评审人数**：1

## 项目简介

纯前端零后端 W3C Subresource Integrity (SRI) 调试与 HTML 审计器：支持基于 Web Crypto API 的 SHA-256/384/512 实时摘要生成，以及 5 类 HTML 标签安全审计（SRI-001~005：明文 HTTP、外部脚本/样式缺少 integrity、弱哈希/错误 Base64 字节长度/空选项后缀 ?、无有效强哈希、缺失或非法 crossorigin）。

## V0–V3 迭代与评审记录

- **V0**：完成历史 992 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证与首轮自检。
- **V2**：独立评审员 B 评 REQUEST_CHANGES：指出 extractTags 未剔除 HTML 注释且属性值内含 > 会提前截断标签、多词 rel（如 alternate stylesheet）漏检、无效 crossorigin 值未告警，以及空选项后缀 ? 未判无效。
- **V3**：已修复注释剥离、引号安全标签匹配、空白分词 rel 检查、crossorigin 白名单校验及空 ? 拒绝逻辑，经 Node VM 边界回归测试验证 PASS。

## 参考资料

- [W3C Recommendation — Subresource Integrity (SRI)](https://www.w3.org/TR/SRI/)
- [MDN Web Docs — Subresource Integrity](https://developer.mozilla.org/en-US/docs/Web/Security/Subresource_Integrity)
- [OWASP Cheat Sheet Series — Third Party Javascript Management](https://cheatsheetseries.owasp.org/cheatsheets/Third_Party_Javascript_Management_Cheat_Sheet.html)
