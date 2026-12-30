# PocketBase 部署配置与集合 API 规则安全审计器

- **项目编号**：`pocketbase-cli-baas-sec-auditor--gem40j7--p06`
- **批次 / 槽位**：`20261231-gem-40j7` / `P06`
- **类别**：`C`（安全配置静态审计与协议调试工具）
- **入口文件**：`audit_pocketbase.py`
- **独立评审人次**：1

## 项目简介

静态审计 PocketBase JSON/CLI 部署配置与 Collection API Rules，检测非回环明文 HTTP 绑定、空白/永真（true / 1=1）公开写规则、敏感集合 listRule/viewRule 匿名读取及硬编码 SMTP/S3 凭据。

## 迭代记录（V0—V3）

- **V0**：完成零重叠核查与 `lab/coordination` 登记。
- **V1**：完成核心实现与自动化测试/基准实验。
- **V2**：完成 1 名独立只读评审员深度审查。
- **V3**：V2 独立评审 MAJOR：发现空格/永真规则绕过、敏感集合漏检 viewRule、明文 http 与 https 共存漏报及空环境变量占位符绕过；V3 全部修复并补齐 ::1 回环识别，--self-test 2/2 通过。

## 权威参照

- [PocketBase Docs — API Rules and Filters](https://pocketbase.io/docs/api-rules-and-filters/)
- [PocketBase Docs — Going to Production Hardening](https://pocketbase.io/docs/going-to-production/)
- [OWASP API Security Top 10 (2023) — Broken Object Level Authorization](https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/)
