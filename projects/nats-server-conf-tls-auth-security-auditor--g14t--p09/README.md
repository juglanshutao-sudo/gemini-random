# NATS Server 配置文件 TLS / 认证与监控端点安全审计器

- **批次 / 槽位**: `20261230-g14t` / `P09`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

面向 NATS Server 配置文件的离线静态安全审计 CLI，识别顶层无 TLS、明文硬编码密码/令牌、`no_auth_user` 匿名降级、`allow_non_tls: true`、公网明文监控端口 `http_port`/`http`、JetStream 未加密落盘以及集群/叶子节点明文通信。

## 核心机制

采用花括号深度平衡的顶层块解析器，严格区分顶层客户端 `tls {}` 与 `cluster {}`/`leafnodes {}` 内部 TLS、正确解析嵌套 `jetstream {}` 块、放行仅绑定回环地址的 `http: "127.0.0.1:8222"`，并精准区分真实 bcrypt 哈希（`$2a$`/`$2b$`/`$2y$`）与 `$` 开头的明文密码（如 `$upersecret`）。

## V2–V3 实测结果与验收结论

全部 V2 单元测试与红队用例 PASS：成功识别仅配 `cluster { tls {} }` 而缺失顶层客户端 TLS 的伪安全配置、捕获 `$upersecret` 明文密码、放行合法回环 `http: "127.0.0.1:8222"` 并正确解析嵌套 `jetstream {}` 块，SARIF 2.1.0 验证通过。

## V2 独立对抗评审整改摘要

- 重构为花括号深度平衡解析器，独立追踪顶层客户端 TLS 与 `cluster`/`leafnodes` 内部 TLS，并修复嵌套 `jetstream {}` 块截断问题。
- 收紧密码哈希判定为严格 bcrypt 前缀（`$2a$`/`$2b$`/`$2y$`）与 NKey 公钥前缀，封堵 `$upersecret` 绕过；允许回环 `http: 127.0.0.1:8222` 消除误报。
- 补齐引号感知 `#`/`//` 注释剥离与 SARIF 2.1.0 输出。

## 真实需求证据

- https://github.com/nats-io/nats-server/issues/5124
- https://github.com/nats-io/nats-server/issues/6407
- https://github.com/nats-io/nats-server/issues/6928
- https://github.com/nats-io/nats-server/issues/7650
- https://github.com/nats-io/nats-server/issues/7927
- https://github.com/nats-io/nats-server/issues/9032

## 参考项目与文献

- https://docs.nats.io/learn/security/encryption
- https://docs.nats.io/concepts/security
- https://docs.nats.io/learn/monitoring/monitoring-endpoints
