# Neo4j neo4j.conf 图数据库安全审计器

- **项目编号**: `neo4j-conf-graphdb-sec-auditor--gem36e3--p06`（批次 `20261231-gem-36e3` / 槽位 `P06`）
- **分类**: C — 真实运维安全审计与协议调试工具
- **入口文件**: `audit_neo4j.py`
- **独立评审数**: 1

## 概述

静态审计 Neo4j 认证开关、Bolt TLS、通配符 unrestricted 存储过程、本地 CSV file:// 导入、import 目录规范化与监听地址暴露。

## V3 修订与复验

V2 独立评审指出引号/双斜杠路径绕过与分协议监听地址漏检；V3 已补充引号剥离、路径归一化与 Bolt/HTTP/HTTPS 监听检查。

## 权威参照

- [Neo4j Operations Manual — Security Settings](https://neo4j.com/docs/operations-manual/current/configuration/configuration-settings/)
- [Neo4j Operations Manual — SSL Framework](https://neo4j.com/docs/operations-manual/current/security/ssl-framework/)
- [OWASP Configuration Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html)
