# ArangoDB arangod.conf 多模数据库静态安全审计器

- **项目 ID**：`arangodb-conf-multimodel-sec-auditor--gem38g5--p07`
- **所属批次**：`20261231-gem-38g5`（槽位 `P07`，类别 `C` — 真实运维安全审计与协议调试工具）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`audit_arangodb.py`
- **独立评审**：1 名独立只读评审员

## 项目简介
审计 ArangoDB 主配置 arangod.conf，检测关闭鉴权、未加密 tcp:///http:// 监听与通配符绑定、弱 TLS 协议版本（<5）、开启 javascript.allow-admin-execute、硬编码 jwt-secret 及缺失审计日志等 7 类风险。

## 真实需求证据
ArangoDB 支持服务端 JavaScript Foxx/Admin 执行，未启用鉴权与 TLS 暴露端口将直接演变为数据库级远程代码执行风险。

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 1 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：V2 独立评审发现 [section] # comment 行内注释导致节名失效以及 http:// 端点绕过 AR-TLS-01（MAJOR）；V3 先剥离注释再解析节名，要求 endpoint 必须为 ssl:///https:///unix://，并修复反斜杠转义对，自测通过（insecure=7, hardened=0）。

## 权威参照
- [ArangoDB Docs — Security & Authentication](https://docs.arangodb.com/stable/operations/security/)
- [ArangoDB Docs — TLS / SSL Configuration Options](https://docs.arangodb.com/stable/components/arangodb-server/options/#ssl)
- [OWASP Database Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Database_Security_Cheat_Sheet.html)
