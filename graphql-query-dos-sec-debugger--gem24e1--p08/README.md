# GraphQL 查询深度与别名 DoS 安全调试器

- **项目 ID**：`graphql-query-dos-sec-debugger--gem24e1--p08`
- **批次**：`20261230-gem-24e1`（槽位 `P08`）
- **类别**：C · 离线安全配置审计 CLI
- **入口文件**：`index.html`
- **当前状态**：已完成（V3） · 独立评审数：1

## 项目概述

纯前端离线 GraphQL 静态安全调试器，内置词法/语法分析与记忆化 DAG 展开检测，实时评估查询最大嵌套深度、可达别名批量放大（Alias Batching）、循环 Fragment 展开、生产内省字段与复杂度评分（全链路 escapeHtml 防 XSS）。

## 真实需求证据

GraphQL API 面临深层嵌套、别名批量爆破 OTP 与 Fragment 指数展开等资源耗尽 DoS 攻击，开发与安全工程师需在上线前离线调试查询复杂度阈值。

## V0—V3 迭代摘要

- **V0**：完成与历史 368 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成实现与自动化自测/实验验证。
- **V2**：接受 1 名独立只读评审审计。
- **V3**：引入 Fragment 记忆化（memo Map）与复杂度上界截断，彻底消除非循环 DAG 指数展开导致调试器自身卡死的 MAJOR 缺陷；改为仅统计可达操作的别名/字段/内省，并检测重复 Fragment 定义。

## 权威参考资料

- [OWASP GraphQL Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/GraphQL_Cheat_Sheet.html)
- [OWASP API Security Top 10 — API4 Unrestricted Resource Consumption](https://owasp.org/API-Security/editions/2023/en/0xa4-unrestricted-resource-consumption/)
- [GraphQL Specification (October 2021)](https://spec.graphql.org/October2021/)
