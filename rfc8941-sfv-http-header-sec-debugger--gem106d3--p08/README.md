# RFC 8941 结构化 HTTP 头（Structured Field Values）解析与安全调试器

- **项目编号**：`rfc8941-sfv-http-header-sec-debugger--gem106d3--p08`（Batch 106 / `20270102-gem-106d3` / `P08`）
- **类别**：`C` — 真实安全需求配置审计与协议调试工具
- **入口文件**：`index.html`
- **探索研发项目**：否（1 名独立评审）
- **真实需求证据**：是
- **当前状态**：`V3 已完成`

## 项目概述

面向现代 Web 安全头（`Sec-CH-UA`、`Cache-Status`、`Priority`、`Signature-Input`）调试需求，纯前端实现 RFC 8941 / RFC 9651 Dictionary、List、Item 严格解析器、规范序列化器与常见注入/截断/越界数字安全审计。

## V0—V3 迭代记录

1. **V0**：完成全历史 1,680 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2（独立评审）**：独立评审 B（PASS_WITH_FIXES）指出：RFC 8941 规范中 Integer 上限为 ±999,999,999,999,999（15 位）且 Decimal 小数位不超过 3 位，需强化越界与非法控制字符校验。
4. **V3（修复与复验）**：补充严格位数范围校验与规范化输出预览，Node.js VM 解析与执行测试全通过。

## 权威参照（≥3）

- [RFC 8941 — Structured Field Values for HTTP (IETF)](https://datatracker.ietf.org/doc/html/rfc8941)
- [RFC 9651 — Structured Field Values for HTTP (Updated Standard)](https://datatracker.ietf.org/doc/html/rfc9651)
- [HTTPWG Structured Field Tests Suite](https://github.com/httpwg/structured-field-tests)
