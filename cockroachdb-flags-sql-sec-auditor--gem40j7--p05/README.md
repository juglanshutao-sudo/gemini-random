# CockroachDB 启动参数与 systemd 静态安全审计器

- **项目编号**：`cockroachdb-flags-sql-sec-auditor--gem40j7--p05`
- **批次 / 槽位**：`20261231-gem-40j7` / `P05`
- **类别**：`C`（安全配置静态审计与协议调试工具）
- **入口文件**：`audit_cockroachdb.py`
- **独立评审人次**：1

## 项目简介

零依赖静态审计 CockroachDB 启动命令与 systemd ExecStart 配置，检测 --insecure、无证书目录、--accept-sql-without-tls、明文静态存储 plain:、广域网监听暴露与缺失 SQL 审计日志配置。

## 迭代记录（V0—V3）

- **V0**：完成零重叠核查与 `lab/coordination` 登记。
- **V1**：完成核心实现与自动化测试/基准实验。
- **V2**：完成 1 名独立只读评审员深度审查。
- **V3**：V2 独立评审 MINOR：发现 IPv6 裸 ::1 误判、Go pflag 布尔值 0/no/off 误报、PLAIN: 大小写遗漏与 --log-config-file 支持缺口；V3 全部修复并通过 --self-test 2/2 复验。

## 权威参照

- [CockroachDB Docs — Security Overview & TLS Hardening](https://www.cockroachlabs.com/docs/stable/security-reference/security-overview.html)
- [CockroachDB Docs — cockroach start Flags Reference](https://www.cockroachlabs.com/docs/stable/cockroach-start.html)
- [CockroachDB Docs — Encryption at Rest](https://www.cockroachlabs.com/docs/stable/encryption.html)
