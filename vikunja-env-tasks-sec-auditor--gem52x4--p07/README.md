# Vikunja 自托管任务管理平台 .env 安全审计器

- **项目 ID**：`vikunja-env-tasks-sec-auditor--gem52x4--p07`
- **所属批次**：`20261231-gem-52x4`（槽位 `P07`）
- **类别**：C · 真实需求安全审计与协议调试工具
- **入口文件**：`audit_vikunja.py`
- **独立评审份数**：1（状态：已完成 V3）
## 项目概述

针对 Vikunja 自托管部署的 9 项 .env 安全基线检查器，检测 JWT 签名密钥、数据库密码与 SSLMode、HTTPS 公开地址、默认开放注册、CORS 通配、IPv4/IPv6 通配监听接口、邮件强制 SSL 及 Prometheus 指标鉴权；--self-test 实测 insecure=9 / hardened=0。

## V0—V3 迭代与评审修复记录

- **V0**：完成历史 816 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码、单元测试/对照实验与首轮运行验证。
- **V2**：组织 1 名独立只读评审员完成代码、边界条件与统计严谨性审计。
- **V3**：采纳独立评审意见：补全 export 与行内注释剥离，VIKUNJA_DATABASE_TYPE=sqlite 时跳过 VKJ-003 避免误报，未设置或裸 :: 监听接口均纳入 VKJ-007 告警，并以 urlparse 严格校验 PUBLICURL。

## 权威参照

- [Vikunja Docs — Configuration Options](https://vikunja.io/docs/config-options/)
- [OWASP REST Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html)
- [CWE-942: Permissive Cross-domain Policy with Untrusted Domains](https://cwe.mitre.org/data/definitions/942.html)
