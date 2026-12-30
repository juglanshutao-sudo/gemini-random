# Reporting-Endpoints 与 NEL 浏览器遥测响应头安全调试器

- **项目编号**：`reporting-endpoints-nel-header-debugger--gem43n4--p08`（Batch `20261231-gem-43n4` / `P08`）
- **分类**：C — 安全审计与协议诊断工程工具（含真实需求证据）
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

纯前端交互式 HTTP Reporting-Endpoints、Report-To 与 NEL（Network Error Logging）响应头解析与安全审计工具，校验 HTTPS 端点协议、JSON 语法、分组绑定与采样率边界。

## 真实需求证据

Web 安全工程师在迁移旧版 Report-To 至 W3C Reporting-Endpoints 并配置 NEL 遥测时，常因组名拼写失配、HTTP 非安全端点或畸形 JSON 导致线上故障上报静默失效。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 672 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #2 发现升级为严格 new URL(...).protocol==='https:' 校验、JSON.parse 解析 Report-To（新增 REP-000/REP-003 规则），并在 NEL-003 中校对 epNames ∪ rtGroups 并集；Node vm 实测脆弱样例检出 5 项、加固样例 0 项。

## 权威参考（≥3）

- [W3C Reporting API Specification](https://www.w3.org/TR/reporting-1/)
- [W3C Network Error Logging (NEL) Specification](https://www.w3.org/TR/network-error-logging/)
- [MDN Web Docs: Reporting-Endpoints Header](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Reporting-Endpoints)
