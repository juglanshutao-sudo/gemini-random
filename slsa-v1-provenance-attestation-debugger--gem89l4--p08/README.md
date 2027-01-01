# SLSA v1.0 供应链构建出处证明 (in-toto Provenance) 离线结构调试器

- **项目编号**：`slsa-v1-provenance-attestation-debugger--gem89l4--p08`（Batch `20270101-gem-89l4` / 槽位 `P08`）
- **类别**：C — 离线安全配置审计与协议调试工具
- **当前阶段**：`V3`（已完成，独立评审：1 名）
- **入口文件**：`index.html`

## 概述
纯客户端离线 SLSA v1.0 / in-toto Statement v1 构建出处 JSON 校验与调试工具，检查 _type、predicateType、subject 摘要（sha256/sha512）、buildType/builder.id HTTPS URI、resolvedDependencies 摘要钉扎与 ISO-8601 时间单调性。V3 修复 null/数组根节点崩溃、单引号 XSS 转义、独立时间戳校验及 sha512 摘要兼容。

## 迭代记录（V0 → V3）
- **V0**：完成历史 1,408 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成核心实现与可复现验证脚本运行。
- **V2**：组织 1 名独立只读子智能体评审。
- **V3**：根据独立评审意见，强化根节点与数组元素非对象类型守卫（防 null/array 异常），在 escHtml() 补全单引号转义，支持 subject sha512 摘要并独立校验 startedOn/finishedOn 合法性。

## 参考资料
- [SLSA v1.0 Specification — Provenance Format (https://slsa.dev/provenance/v1)](https://slsa.dev/spec/v1.0/provenance)
- [in-toto Attestation Framework — Statement v1 Specification](https://github.com/in-toto/attestation/blob/main/spec/v1/statement.md)
- [NIST SP 800-218 — Secure Software Development Framework (SSDF)](https://csrc.nist.gov/publications/detail/sp/800-218/final)
