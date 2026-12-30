# PgBouncer pgbouncer.ini 认证降级与 TLS 传输安全审计器

- **项目编号**：`pgbouncer-ini-auth-tls-sec-auditor--gem32a9--p06`
- **所属批次**：`20261230-gem-32a9`（槽位 `P06`）
- **类别**：`C` — 安全配置审计与协议合规工程工具
- **入口文件**：`pgbouncer_auditor.py`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

静态审计 PgBouncer pgbouncer.ini 中的 auth_type 认证降级（trust/any/md5）、缺失 auth_file、禁用 client/server TLS、0.0.0.0 暴露与弱 TLS 协议版本（TLSv1.0/1.1），输出分级修复建议。

## 真实需求证据

PostgreSQL 生产连接池普遍使用 PgBouncer，误设 auth_type=trust/md5、关闭 client/server_tls_sslmode 或暴露 0.0.0.0 会导致凭证窃取与未授权访问。

## V0–V3 迭代与评审记录

- **V0**：完成零重叠立项核查、真实参照调研与 `lab/coordination` 登记。
- **V1**：完成核心源码实现与真实测试/基准验证。
- **V2 独立评审**：独立评审员 #2 检出 MAJOR 误报：PGB-006 正则 \btlsv1\b 将合法的 tlsv1.2/tlsv1.3 误判为弱协议，并指出缺少 auth_file 检查。
- **V3 修复复验**：V3 修复 PGB-006 为 \btlsv1(?!\.)\b 消除 TLS 1.2/1.3 误报，补全 PGB-008 auth_file 审计并新增 TLS 1.2/1.3 防回归用例（--self-test 3/3 PASSED）。

## 权威参照

- [PgBouncer Official Configuration Reference](https://www.pgbouncer.org/config.html)
- [PostgreSQL Documentation — Client Authentication](https://www.postgresql.org/docs/current/client-authentication.html)
- [CIS PostgreSQL Benchmark](https://www.cisecurity.org/benchmark/postgresql)
